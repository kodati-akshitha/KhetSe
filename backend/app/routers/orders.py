from decimal import Decimal, ROUND_HALF_UP

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Notification, Order, OrderItem, PaymentIntent, Product, User
from ..schemas import OrderIn
from ..security import current_user, require_role
from ..services.notify import NotificationDeliveryError, notify_user
from ..services.payments import (
    InvalidPaymentSignature,
    PaymentNotCaptured,
    PaymentProviderError,
    verify_and_capture,
)

router = APIRouter(prefix="/api", tags=["orders"])
STEPS = ["Placed", "Accepted", "Packed", "Out for delivery", "Delivered"]


def order_json(o: Order):
    return {"id": o.id, "code": o.code, "status": o.status, "status_text": STEPS[o.status], "total": o.total,
            "address": o.address, "payment_method": o.payment_method, "paid": o.paid,
            "created_at": o.created_at.strftime("%d %b %Y, %I:%M %p"),
            "farmer_name": o.farmer.name, "customer_name": o.customer.name, "customer_phone": o.customer.phone,
            "items": [{"name": i.name, "unit": i.unit, "price": i.price, "qty": i.qty} for i in o.items]}


def _amount_in_paise(lines):
    total = sum(
        (Decimal(str(product.price)) * quantity for product, quantity in lines),
        Decimal("0"),
    )
    return int((total * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


@router.post("/orders")
def place_order(data: OrderIn, user: User = Depends(require_role("customer")), db: Session = Depends(get_db)):
    by_farmer = {}
    quantities = {}
    for line in data.items:
        quantities[line.product_id] = quantities.get(line.product_id, 0) + line.qty

    products = []
    for product_id, quantity in quantities.items():
        p = db.query(Product).filter_by(id=product_id).with_for_update().first()
        if not p:
            raise HTTPException(404, "A product in your cart no longer exists")
        if quantity < p.min_qty or quantity > p.stock:
            raise HTTPException(400, f"{p.name}: choose between {p.min_qty} and {p.stock} {p.unit}")
        products.append((p, quantity))
        by_farmer.setdefault(p.farmer_id, []).append((p, quantity))

    intent = None
    if data.payment_method == "Razorpay":
        if not (data.razorpay_order_id and data.razorpay_payment_id and data.razorpay_signature):
            raise HTTPException(400, "Razorpay payment details are required")
        intent = db.query(PaymentIntent).filter_by(
            user_id=user.id,
            gateway_order_id=data.razorpay_order_id,
        ).with_for_update().first()
        if not intent:
            raise HTTPException(404, "Payment order not found")
        if intent.status == "paid":
            existing = db.query(Order).filter_by(payment_intent_id=intent.id).order_by(Order.id).all()
            return [order_json(order) for order in existing]
        if intent.status != "pending" or intent.amount != _amount_in_paise(products):
            raise HTTPException(400, "Payment amount does not match your cart")
        try:
            verify_and_capture(
                data.razorpay_order_id,
                data.razorpay_payment_id,
                data.razorpay_signature,
                intent.amount,
            )
        except InvalidPaymentSignature as error:
            raise HTTPException(400, "Razorpay payment could not be verified") from error
        except PaymentNotCaptured as error:
            raise HTTPException(400, "Razorpay payment has not been captured") from error
        except PaymentProviderError as error:
            raise HTTPException(502, str(error)) from error
    elif any((data.razorpay_order_id, data.razorpay_payment_id, data.razorpay_signature)):
        raise HTTPException(400, "Razorpay details are not valid for this payment method")

    created = []
    for farmer_id, lines in by_farmer.items():
        total = sum(p.price * q for p, q in lines)
        order = Order(customer_id=user.id, farmer_id=farmer_id, total=total, address=data.address,
                      payment_method=data.payment_method, paid=data.payment_method == "Razorpay",
                      payment_intent_id=intent.id if intent else None)
        db.add(order)
        db.flush()                                   # gives the order an id
        order.code = f"KS{1000 + order.id}"
        for p, q in lines:
            p.stock -= q
            order.items.append(OrderItem(name=p.name, unit=p.unit, price=p.price, qty=q))
        created.append(order)
    if intent:
        intent.status = "paid"
    db.commit()

    delivery_errors = []
    for o in created:
        how = f"paid by {o.payment_method}" if o.paid else "pay on delivery"
        try:
            notify_user(db, user, f"Order {o.code} confirmed",
                        f"Order {o.code} confirmed. Rs {o.total:.0f} ({how}). Farmer: {o.farmer.name}.")
        except NotificationDeliveryError as error:
            delivery_errors.append(str(error))
        try:
            notify_user(db, o.farmer, f"New order {o.code}",
                        f"New order {o.code} from {user.name}, Rs {o.total:.0f}. Please accept it.")
        except NotificationDeliveryError as error:
            delivery_errors.append(str(error))
    db.commit()
    if delivery_errors:
        raise HTTPException(502, "Order placed, but notification delivery failed: " + "; ".join(delivery_errors))
    return [order_json(o) for o in created]


@router.get("/orders/mine")
def my_orders(user: User = Depends(require_role("customer")), db: Session = Depends(get_db)):
    rows = db.query(Order).filter_by(customer_id=user.id).order_by(Order.id.desc()).all()
    return [order_json(o) for o in rows]


@router.get("/orders/farmer")
def farmer_orders(user: User = Depends(require_role("farmer")), db: Session = Depends(get_db)):
    rows = db.query(Order).filter_by(farmer_id=user.id).order_by(Order.id.desc()).all()
    return [order_json(o) for o in rows]


@router.patch("/orders/{order_id}/next")
def next_status(order_id: int, user: User = Depends(require_role("farmer")), db: Session = Depends(get_db)):
    o = db.query(Order).filter_by(id=order_id, farmer_id=user.id).first()
    if not o:
        raise HTTPException(404, "Order not found")
    if o.status >= 4:
        raise HTTPException(400, "Order is already delivered")
    o.status += 1
    if o.status == 4 and o.payment_method == "COD":
        o.paid = True
    db.commit()
    try:
        notify_user(db, o.customer, f"Order {o.code}: {STEPS[o.status]}", f"Order {o.code} is now: {STEPS[o.status]}.")
    except NotificationDeliveryError as error:
        raise HTTPException(502, f"Order updated, but notification delivery failed: {error}") from error
    return order_json(o)


@router.get("/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter_by(user_id=user.id).order_by(Notification.id.desc()).limit(50).all()
    return [{"kind": n.kind, "subject": n.subject, "body": n.body,
             "created_at": n.created_at.strftime("%d %b %Y, %I:%M %p")} for n in rows]
