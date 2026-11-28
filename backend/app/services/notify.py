"""Sends SMS and email using configured providers or explicit development output."""
import logging
import os
import re
import smtplib
from email.message import EmailMessage
from sqlalchemy.orm import Session
from ..models import Notification, User


logger = logging.getLogger(__name__)


class NotificationDeliveryError(RuntimeError):
    pass


def send_sms(phone: str, text: str) -> str | None:
    account_sid = (os.getenv("TWILIO_ACCOUNT_SID") or os.getenv("TWILIO_SID", "")).strip()
    auth_token = (os.getenv("TWILIO_AUTH_TOKEN") or os.getenv("TWILIO_TOKEN", "")).strip()
    api_key_sid = os.getenv("TWILIO_API_KEY_SID", "").strip()
    api_key_secret = os.getenv("TWILIO_API_KEY_SECRET", "").strip()
    sender = os.getenv("TWILIO_FROM", "").strip()
    messaging_service_sid = os.getenv("TWILIO_MESSAGING_SERVICE_SID", "").strip()
    configured_values = (
        account_sid, auth_token, api_key_sid, api_key_secret, sender, messaging_service_sid
    )
    if not any(configured_values):
        if os.getenv("DEV_MODE", "1") == "1":
            print(f"[SMS to {phone}] {text}")
            return
        raise RuntimeError("SMS provider is not configured")

    if not account_sid or bool(api_key_sid) != bool(api_key_secret):
        raise RuntimeError("Twilio account and complete authentication credentials are required")
    if bool(sender) == bool(messaging_service_sid):
        raise RuntimeError("Configure exactly one Twilio sender number or messaging service SID")
    if api_key_sid:
        client_credentials = (api_key_sid, api_key_secret)
        client_options = {"account_sid": account_sid}
    elif auth_token:
        client_credentials = (account_sid, auth_token)
        client_options = {}
    else:
        raise RuntimeError("Configure a Twilio auth token or API key pair")

    phone = phone.strip()
    if re.fullmatch(r"[0-9]{10}", phone):
        recipient = "+91" + phone
    elif re.fullmatch(r"\+91[0-9]{10}", phone):
        recipient = phone
    else:
        raise RuntimeError("Recipient phone number must be a 10-digit Indian number")

    from twilio.base.exceptions import TwilioException
    from twilio.rest import Client
    try:
        client = Client(*client_credentials, **client_options)
        if messaging_service_sid:
            message = client.messages.create(
                to=recipient,
                messaging_service_sid=messaging_service_sid,
                body=text,
            )
        else:
            message = client.messages.create(to=recipient, from_=sender, body=text)
    except TwilioException as error:
        logger.error("Twilio could not send an SMS")
        raise RuntimeError("SMS delivery failed") from error
    return message.sid or "sent"


def send_email(to: str, subject: str, body: str):
    host, user, password = (
        os.getenv("SMTP_HOST"),
        os.getenv("SMTP_USER"),
        os.getenv("SMTP_PASS"),
    )
    if not (host and user and password):
        if os.getenv("DEV_MODE", "1") == "1":
            print(f"[EMAIL to {to}] {subject} - {body}")
            return
        raise RuntimeError("Email provider is not configured")

    try:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = user, to, subject
        msg.set_content(body)
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587"))) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
    except (OSError, ValueError, smtplib.SMTPException) as error:
        logger.exception("SMTP could not send an email")
        raise RuntimeError("Email delivery failed") from error


def notify_user(db: Session, user: User, subject: str, body: str):
    """Saves one SMS and one email record, then sends both."""
    db.add(Notification(user_id=user.id, kind="SMS", subject="", body=body))
    db.add(Notification(user_id=user.id, kind="Email", subject=subject, body=body))
    db.commit()

    errors = []
    try:
        send_sms(user.phone, body)
    except RuntimeError as error:
        errors.append(str(error))
    try:
        send_email(user.email, subject, body)
    except RuntimeError as error:
        errors.append(str(error))
    if errors:
        raise NotificationDeliveryError("; ".join(errors))
