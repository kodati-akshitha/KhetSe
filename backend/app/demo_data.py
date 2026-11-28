from .database import SessionLocal
from .models import Product, User


DEMO_FARMERS = [
    {
        "name": "Ramesh Kumar",
        "phone": "9000000091",
        "email": "ramesh@example.test",
        "place": "Karimnagar",
        "products": [
            ("Tomatoes", "Vegetables", "small", "kg", 30, 100, 1, "Premium fresh", "tomatoes.svg"),
            ("Potatoes", "Vegetables", "bulk", "kg", 25, 200, 10, "Grade A", "potatoes.svg"),
            ("Onions", "Vegetables", "small", "kg", 32, 90, 1, "Fresh harvest", None),
            ("Garlic", "Vegetables", "bulk", "kg", 110, 50, 5, "Aromatic and fresh", None),
            ("Cauliflower", "Vegetables", "small", "piece", 35, 60, 1, "Fresh quality", None),
            ("Apples", "Fruits", "small", "kg", 140, 70, 1, "Crisp and sweet", None),
            ("Oranges", "Fruits", "bulk", "kg", 65, 100, 5, "Juicy seasonal fruit", None),
            ("Grapes", "Fruits", "small", "kg", 90, 45, 1, "Naturally sweet", None),
            ("Guava", "Fruits", "small", "kg", 55, 55, 1, "Tree ripened", None),
            ("Papaya", "Fruits", "bulk", "kg", 40, 80, 5, "Fresh quality", None),
        ],
    },
    {
        "name": "Lakshmi Devi",
        "phone": "9000000092",
        "email": "lakshmi@example.test",
        "place": "Jagtial",
        "products": [
            ("Carrots", "Vegetables", "small", "kg", 40, 80, 1, "Farm fresh", "carrots.svg"),
            ("Spinach", "Vegetables", "bulk", "kg", 20, 60, 5, "Organic", "spinach.svg"),
            ("Broccoli", "Vegetables", "small", "kg", 75, 35, 1, "Fresh green florets", None),
            ("Cucumber", "Vegetables", "bulk", "kg", 28, 90, 5, "Crisp and cool", None),
            ("Brinjal", "Vegetables", "small", "kg", 38, 70, 1, "Farm fresh", None),
            ("Watermelon", "Fruits", "small", "kg", 30, 75, 1, "Juicy and refreshing", None),
            ("Pineapple", "Fruits", "small", "piece", 50, 40, 1, "Sweet seasonal fruit", None),
            ("Pomegranate", "Fruits", "bulk", "kg", 130, 45, 5, "Fresh quality", None),
            ("Muskmelon", "Fruits", "small", "kg", 38, 65, 1, "Sweet seasonal fruit", None),
            ("Lychee", "Fruits", "bulk", "kg", 125, 35, 5, "Fresh quality", None),
        ],
    },
    {
        "name": "Kavitha",
        "phone": "9000000093",
        "email": "kavitha@example.test",
        "place": "Khammam",
        "products": [
            ("Okra", "Vegetables", "small", "kg", 42, 60, 1, "Tender and fresh", None),
            ("Green Peas", "Vegetables", "bulk", "kg", 65, 40, 5, "Freshly picked", None),
            ("Pumpkin", "Vegetables", "small", "kg", 30, 80, 1, "Farm fresh", None),
            ("Beetroot", "Vegetables", "small", "kg", 36, 55, 1, "Fresh quality", None),
            ("Capsicum", "Vegetables", "bulk", "kg", 58, 45, 5, "Crisp and fresh", None),
            ("Mangoes", "Fruits", "small", "kg", 80, 100, 1, "Naturally ripened", "mangoes.svg"),
            ("Bananas", "Fruits", "bulk", "dozen", 45, 120, 5, "Fresh quality", "bananas.svg"),
            ("Lemons", "Fruits", "small", "kg", 60, 50, 1, "Fresh and tangy", None),
            ("Strawberries", "Fruits", "small", "kg", 180, 25, 1, "Sweet seasonal fruit", None),
            ("Chikoo", "Fruits", "bulk", "kg", 70, 40, 5, "Naturally ripened", None),
        ],
    },
]


PRODUCT_CATALOG_IMAGES = {
    "Capsicum": "capsicum.jpg",
    "Papaya": "papaya.jpg",
    "Pomegranate": "pomegranate.jpg",
    "Pumpkin": "pumpkin.jpg",
    "Strawberries": "strawberries.jpg",
    "Watermelon": "watermelon.jpg",
    "Chikoo": "chikoo.jpg",
}


def seed_demo_data():
    db = SessionLocal()
    try:
        for farmer_data in DEMO_FARMERS:
            farmer = db.query(User).filter_by(
                phone=farmer_data["phone"],
                role="farmer",
            ).first()
            if farmer is None:
                farmer = User(
                    role="farmer",
                    name=farmer_data["name"],
                    phone=farmer_data["phone"],
                    email=farmer_data["email"],
                    place=farmer_data["place"],
                )
                db.add(farmer)
                db.flush()

            for product_data in farmer_data["products"]:
                name, category, kind, unit, price, stock, min_qty, quality, image = product_data
                exists = db.query(Product).filter_by(
                    farmer_id=farmer.id,
                    name=name,
                ).first()
                category_image = (
                    "fruit-assortment.jpg"
                    if category == "Fruits"
                    else "vegetable-assortment.jpg"
                )
                product_image = PRODUCT_CATALOG_IMAGES.get(name)
                if product_image:
                    image_url = f"/uploads/catalog/{product_image}"
                elif image and not image.lower().endswith(".svg"):
                    image_url = f"/uploads/{image}"
                else:
                    image_url = f"/uploads/catalog/{category_image}"
                if exists is None:
                    db.add(Product(
                        farmer_id=farmer.id,
                        name=name,
                        category=category,
                        kind=kind,
                        unit=unit,
                        price=price,
                        stock=stock,
                        min_qty=min_qty,
                        quality=quality,
                        image_url=image_url,
                    ))
                elif not exists.image_url or exists.image_url.lower().endswith(".svg"):
                    exists.image_url = image_url

        demo_customer = db.query(User).filter_by(
            phone="9000000099",
            role="customer",
        ).first()
        if demo_customer is None:
            db.add(User(
                role="customer",
                name="Demo Customer",
                phone="9000000099",
                email="customer@example.test",
                place="Karimnagar",
            ))
        db.commit()
    finally:
        db.close()
