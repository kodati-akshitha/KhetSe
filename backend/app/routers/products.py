import os
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Product, User
from ..schemas import AiFillIn
from ..security import current_user, require_role
from ..services.ai_fill import parse_product_text

router = APIRouter(prefix="/api/products", tags=["products"])
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads")
ALLOWED = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def product_json(p: Product):
    return {"id": p.id, "name": p.name, "category": p.category, "kind": p.kind, "unit": p.unit,
            "price": p.price, "stock": p.stock, "min_qty": p.min_qty, "quality": p.quality,
            "image_url": p.image_url, "farmer_name": p.farmer.name,
            "village": p.farmer.place, "farmer_phone": p.farmer.phone}


def validate_product(category: str, kind: str, price: float, stock: int, min_qty: int):
    if category not in ("Vegetables", "Fruits", "Grains", "Dairy"):
        raise HTTPException(400, "Please choose a valid product category")
    if kind not in ("small", "bulk") or price <= 0 or stock <= 0 or min_qty <= 0:
        raise HTTPException(400, "Please check the product details")


async def save_image(image: Optional[UploadFile]) -> Optional[str]:
    if not image or not image.filename:
        return None
    if image.content_type not in ALLOWED:
        raise HTTPException(400, "Photo must be JPG, PNG or WEBP")
    data = await image.read()
    if len(data) > 3 * 1024 * 1024:
        raise HTTPException(400, "Photo must be smaller than 3 MB")
    filename = uuid.uuid4().hex + ALLOWED[image.content_type]
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with open(os.path.join(UPLOAD_DIR, filename), "wb") as f:
        f.write(data)
    return "/uploads/" + filename


@router.get("")
def list_products(kind: Optional[str] = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = db.query(Product).filter(Product.stock > 0)
    if kind in ("small", "bulk"):
        q = q.filter(Product.kind == kind)
    return [product_json(p) for p in q.order_by(Product.id.desc()).all()]


@router.get("/mine")
def my_products(user: User = Depends(require_role("farmer")), db: Session = Depends(get_db)):
    rows = db.query(Product).filter_by(farmer_id=user.id).order_by(Product.id.desc()).all()
    return [product_json(p) for p in rows]


@router.post("")
async def add_product(name: str = Form(...), category: str = Form("Vegetables"),
                      kind: str = Form(...), unit: str = Form(...),
                      price: float = Form(...), stock: int = Form(...), min_qty: int = Form(1),
                      quality: str = Form("Fresh quality"),
                      image: Optional[UploadFile] = File(None),
                      user: User = Depends(require_role("farmer")), db: Session = Depends(get_db)):
    validate_product(category, kind, price, stock, min_qty)
    url = await save_image(image)
    p = Product(farmer_id=user.id, name=name.strip(), category=category, kind=kind, unit=unit,
                price=price, stock=stock, min_qty=min_qty if kind == "bulk" else 1,
                quality=quality.strip() or "Fresh quality", image_url=url)
    db.add(p)
    db.commit()
    db.refresh(p)
    return product_json(p)


@router.put("/{product_id}")
async def update_product(product_id: int, name: str = Form(...), category: str = Form("Vegetables"),
                         kind: str = Form(...), unit: str = Form(...), price: float = Form(...),
                         stock: int = Form(...), min_qty: int = Form(1),
                         quality: str = Form("Fresh quality"), image: Optional[UploadFile] = File(None),
                         user: User = Depends(require_role("farmer")), db: Session = Depends(get_db)):
    p = db.query(Product).filter_by(id=product_id, farmer_id=user.id).first()
    if not p:
        raise HTTPException(404, "Product not found")
    validate_product(category, kind, price, stock, min_qty)
    p.name = name.strip()
    p.category = category
    p.kind = kind
    p.unit = unit
    p.price = price
    p.stock = stock
    p.min_qty = min_qty if kind == "bulk" else 1
    p.quality = quality.strip() or "Fresh quality"
    image_url = await save_image(image)
    if image_url:
        p.image_url = image_url
    db.commit()
    db.refresh(p)
    return product_json(p)


@router.delete("/{product_id}")
def delete_product(product_id: int, user: User = Depends(require_role("farmer")), db: Session = Depends(get_db)):
    p = db.query(Product).filter_by(id=product_id, farmer_id=user.id).first()
    if not p:
        raise HTTPException(404, "Product not found")
    db.delete(p)
    db.commit()
    return {"message": "Removed"}


@router.post("/ai-fill")
def ai_fill(data: AiFillIn, user: User = Depends(require_role("farmer"))):
    return parse_product_text(data.text)
