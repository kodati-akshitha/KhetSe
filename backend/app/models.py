from datetime import datetime
from sqlalchemy import (Boolean, Column, DateTime, Float, ForeignKey, Integer,
                        String, Text, UniqueConstraint)
from sqlalchemy.orm import relationship
from .database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("phone", "role", name="uq_phone_role"),)
    id = Column(Integer, primary_key=True)
    role = Column(String(10), nullable=False)          # farmer or customer
    name = Column(String(100), nullable=False)
    phone = Column(String(10), nullable=False)
    email = Column(String(120), nullable=False)
    place = Column(String(200), nullable=False)        # village (farmer) or address (customer)
    created_at = Column(DateTime, default=datetime.utcnow)


class Otp(Base):
    __tablename__ = "otps"
    id = Column(Integer, primary_key=True)
    phone = Column(String(10), nullable=False)
    role = Column(String(10), nullable=False)
    code = Column(String(6), nullable=False)
    expires_at = Column(DateTime, nullable=False)


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    category = Column(String(30), nullable=False, default="Vegetables")
    kind = Column(String(10), nullable=False)          # small or bulk
    unit = Column(String(20), nullable=False)
    price = Column(Float, nullable=False)
    stock = Column(Integer, nullable=False)
    min_qty = Column(Integer, default=1)
    quality = Column(String(100), nullable=False, default="Fresh quality")
    image_url = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    farmer = relationship("User")


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    customer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    total = Column(Float, nullable=False)
    address = Column(String(255), nullable=False)
    payment_method = Column(String(10), nullable=False)  # Razorpay or COD
    payment_intent_id = Column(Integer, ForeignKey("payment_intents.id"))
    paid = Column(Boolean, default=False)
    status = Column(Integer, default=0)                  # 0 Placed ... 4 Delivered
    created_at = Column(DateTime, default=datetime.utcnow)
    customer = relationship("User", foreign_keys=[customer_id])
    farmer = relationship("User", foreign_keys=[farmer_id])
    items = relationship("OrderItem", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    name = Column(String(100), nullable=False)
    unit = Column(String(20), nullable=False)
    price = Column(Float, nullable=False)
    qty = Column(Integer, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    kind = Column(String(10), nullable=False)            # SMS or Email
    subject = Column(String(150), default="")
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class PaymentIntent(Base):
    __tablename__ = "payment_intents"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    gateway_order_id = Column(String(64), nullable=False, unique=True)
    amount = Column(Integer, nullable=False)  # INR paise
    status = Column(String(20), nullable=False, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)
