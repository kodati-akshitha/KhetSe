import logging
import os
import re
import uuid
from decimal import Decimal, ROUND_HALF_UP

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import PaymentIntent, Product, User
from ..schemas import RazorpayOrderIn
from ..security import require_role
from ..services.payments import PaymentProviderError, create_order


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/payments", tags=["payments"])
ORDER_ID_PATTERN = re.compile(r"^order_[A-Za-z0-9]+$")


def _get_cart(db: Session, items):
    quantities = {}
    for line in items:
        quantities[line.product_id] = quantities.get(line.product_id, 0) + line.qty

    products = {}
    for product_id, quantity in quantities.items():
        product = db.query(Product).filter_by(id=product_id).first()
        if not product:
            raise HTTPException(404, "A product in your cart no longer exists")
        if quantity < product.min_qty or quantity > product.stock:
            raise HTTPException(400, f"{product.name}: choose between {product.min_qty} and {product.stock} {product.unit}")
        products[product_id] = (product, quantity)
    return list(products.values())


def _amount_in_paise(lines):
    total = sum(
        (Decimal(str(product.price)) * quantity for product, quantity in lines),
        Decimal("0"),
    )
    return int((total * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


@router.post("/razorpay/order")
def create_razorpay_order(
    data: RazorpayOrderIn,
    user: User = Depends(require_role("customer")),
    db: Session = Depends(get_db),
):
    key_id = os.getenv("RAZORPAY_KEY_ID", "").strip()
    if not key_id or not os.getenv("RAZORPAY_KEY_SECRET", "").strip():
        raise HTTPException(503, "Razorpay test credentials are not configured")

    amount = _amount_in_paise(_get_cart(db, data.items))
    receipt = f"ks{user.id}-{uuid.uuid4().hex[:16]}"
    try:
        gateway_order = create_order(amount, receipt)
    except PaymentProviderError as error:
        logger.error("Could not create Razorpay order: %s", error)
        raise HTTPException(502, str(error)) from error

    gateway_order_id = gateway_order.get("id") if isinstance(gateway_order, dict) else None
    if (not isinstance(gateway_order_id, str)
            or not ORDER_ID_PATTERN.fullmatch(gateway_order_id)
            or gateway_order.get("amount") != amount
            or gateway_order.get("currency") != "INR"):
        logger.error("Razorpay returned an order with unexpected amount or currency")
        raise HTTPException(502, "Razorpay returned an invalid payment order")

    intent = PaymentIntent(
        user_id=user.id,
        gateway_order_id=gateway_order_id,
        amount=amount,
        status="pending",
    )
    db.add(intent)
    db.commit()
    return {
        "key_id": key_id,
        "order_id": gateway_order_id,
        "amount": amount,
        "currency": "INR",
    }
