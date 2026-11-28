import os
import re
import secrets
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Otp, User
from ..schemas import OtpRequestIn, OtpVerifyIn, RegisterIn
from ..security import create_token, current_user
from ..services.notify import send_sms

router = APIRouter(prefix="/api/auth", tags=["auth"])


def user_json(u: User):
    return {"id": u.id, "role": u.role, "name": u.name, "phone": u.phone, "email": u.email, "place": u.place}


@router.post("/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter_by(phone=data.phone, role=data.role).first():
        raise HTTPException(400, "This number is already registered. Please log in.")
    db.add(User(**data.model_dump()))
    db.commit()
    return {"message": "Registered. Now log in."}


@router.post("/request-otp")
def request_otp(data: OtpRequestIn, db: Session = Depends(get_db)):
    if not db.query(User).filter_by(phone=data.phone, role=data.role).first():
        raise HTTPException(404, "Number not found. Please register first.")
    dev_mode = os.getenv("DEV_MODE", "1") == "1"
    dev_otp = os.getenv("DEV_OTP_CODE", "").strip()
    use_dev_otp = dev_mode and bool(dev_otp)
    if use_dev_otp and re.fullmatch(r"[0-9]{6}", dev_otp) is None:
        raise HTTPException(500, "DEV_OTP_CODE must contain exactly six digits")
    db.query(Otp).filter_by(phone=data.phone, role=data.role).delete()
    code = dev_otp if use_dev_otp else f"{secrets.randbelow(900000) + 100000:06d}"
    db.add(Otp(phone=data.phone, role=data.role, code=code, expires_at=datetime.utcnow() + timedelta(minutes=5)))
    db.commit()
    message_sid = None
    if not use_dev_otp:
        try:
            message_sid = send_sms(data.phone, f"Your KhetSe OTP is {code}. It is valid for 5 minutes.")
        except RuntimeError as error:
            db.query(Otp).filter_by(phone=data.phone, role=data.role).delete()
            db.commit()
            raise HTTPException(503, str(error)) from error
    reply = {"message": "OTP sent"}
    if dev_mode and message_sid is None:
        reply["dev_otp"] = code
    return reply


@router.post("/verify-otp")
def verify_otp(data: OtpVerifyIn, db: Session = Depends(get_db)):
    otp = db.query(Otp).filter_by(phone=data.phone, role=data.role).first()
    if not otp or otp.code != data.otp:
        raise HTTPException(400, "Wrong OTP. Try again.")
    if otp.expires_at < datetime.utcnow():
        raise HTTPException(400, "OTP expired. Request a new one.")
    db.delete(otp)
    db.commit()
    user = db.query(User).filter_by(phone=data.phone, role=data.role).first()
    return {"token": create_token(user.id), "user": user_json(user)}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_json(user)
