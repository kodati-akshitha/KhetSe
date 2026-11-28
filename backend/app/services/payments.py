import base64
import hashlib
import hmac
import json
import logging
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


logger = logging.getLogger(__name__)
API_URL = "https://api.razorpay.com/v1"
GATEWAY_ID_PATTERN = re.compile(r"^(order|pay)_[A-Za-z0-9]+$")


class PaymentProviderError(Exception):
    pass


class InvalidPaymentSignature(Exception):
    pass


class PaymentNotCaptured(Exception):
    pass


def credentials():
    key_id = os.getenv("RAZORPAY_KEY_ID", "").strip()
    key_secret = os.getenv("RAZORPAY_KEY_SECRET", "").strip()
    if not key_id or not key_secret:
        return None
    return key_id, key_secret


def _request(method, path, payload=None):
    configured = credentials()
    if not configured:
        raise PaymentProviderError("Razorpay credentials are not configured.")
    key_id, key_secret = configured
    auth = base64.b64encode(f"{key_id}:{key_secret}".encode()).decode()
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(
        API_URL + path,
        data=body,
        method=method,
        headers={
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=15) as response:
            try:
                return json.loads(response.read().decode())
            except json.JSONDecodeError as error:
                raise PaymentProviderError("Razorpay returned an invalid response.") from error
    except HTTPError as error:
        logger.warning("Razorpay API returned HTTP %s", error.code)
        raise PaymentProviderError("Razorpay could not process the payment request.") from error
    except (URLError, TimeoutError) as error:
        logger.error("Could not reach Razorpay: %s", error)
        raise PaymentProviderError("Razorpay is temporarily unreachable.") from error


def create_order(amount, receipt):
    return _request("POST", "/orders", {
        "amount": amount,
        "currency": "INR",
        "receipt": receipt,
    })


def verify_and_capture(order_id, payment_id, signature, amount):
    configured = credentials()
    if not configured:
        raise PaymentProviderError("Razorpay credentials are not configured.")
    if (not GATEWAY_ID_PATTERN.fullmatch(order_id)
            or not GATEWAY_ID_PATTERN.fullmatch(payment_id)
            or not re.fullmatch(r"[a-fA-F0-9]{64}", signature)):
        raise InvalidPaymentSignature

    _, key_secret = configured
    message = f"{order_id}|{payment_id}".encode()
    expected = hmac.new(key_secret.encode(), message, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise InvalidPaymentSignature

    payment = _request("GET", f"/payments/{quote(payment_id, safe='')}")
    if (payment.get("order_id") != order_id
            or payment.get("amount") != amount
            or payment.get("currency") != "INR"):
        raise InvalidPaymentSignature

    if payment.get("status") == "authorized":
        payment = _request(
            "POST",
            f"/payments/{quote(payment_id, safe='')}/capture",
            {"amount": amount, "currency": "INR"},
        )
    if payment.get("status") != "captured":
        raise PaymentNotCaptured
