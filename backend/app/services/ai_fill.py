"""Turns a spoken sentence (already converted to text by the browser) into product fields.
This version uses simple rules. To use a real AI model, replace parse_product_text()
with a call to an LLM API and return the same dictionary keys."""
import re


def parse_product_text(text: str) -> dict:
    t = text.lower()
    qty = re.search(r"(\d+)\s*(kg|kilos?|quintals?|dozen|litres?|liters?)", t)
    price = re.search(r"(?:rs\.?|rupees|₹)\s*(\d+)|(\d+)\s*(?:rs|rupees)", t)

    unit = "kg"
    if qty:
        unit = (qty.group(2).replace("kilos", "kg").replace("kilo", "kg")
                .replace("quintals", "quintal").replace("litres", "litre")
                .replace("liters", "litre").replace("liter", "litre"))

    name = re.split(r"[,.]|\d", t)[0]
    name = re.sub(r"\b(i have|i want to sell|selling|sell|fresh|of)\b", "", name).strip().title()

    is_bulk = bool(re.search(r"bulk|wholesale|quintal", t))
    return {
        "name": name,
        "kind": "bulk" if is_bulk else "small",
        "unit": unit,
        "price": int(price.group(1) or price.group(2)) if price else None,
        "stock": int(qty.group(1)) if qty else None,
    }
