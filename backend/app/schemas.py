from typing import List, Literal
from pydantic import BaseModel, Field

Role = Literal["farmer", "customer"]


class RegisterIn(BaseModel):
    role: Role
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(pattern=r"^[0-9]{10}$")
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    place: str = Field(min_length=2, max_length=200)


class OtpRequestIn(BaseModel):
    phone: str = Field(pattern=r"^[0-9]{10}$")
    role: Role


class OtpVerifyIn(OtpRequestIn):
    otp: str = Field(min_length=6, max_length=6)


class CartLine(BaseModel):
    product_id: int
    qty: int = Field(gt=0)


class OrderIn(BaseModel):
    items: List[CartLine] = Field(min_length=1)
    address: str = Field(min_length=3, max_length=255)
    payment_method: Literal["Razorpay", "COD"]
    razorpay_order_id: str | None = None
    razorpay_payment_id: str | None = None
    razorpay_signature: str | None = None


class RazorpayOrderIn(BaseModel):
    items: List[CartLine] = Field(min_length=1)


class AiFillIn(BaseModel):
    text: str = Field(min_length=2, max_length=500)
