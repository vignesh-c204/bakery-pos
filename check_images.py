"""Shows why product photos are not appearing on the website."""
import os
import re

from app import app, Product

BASE = os.path.dirname(os.path.abspath(__file__))


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def read(*parts):
    path = os.path.join(BASE, *parts)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read()


js = read("static", "home.js")
css = read("static", "home.css")
print("1. static/home.js exists:           ", js is not None)
print("2. home.js has the photo code:      ", bool(js) and "slug(p.name)" in js)
print("3. home.css has the photo style:    ", bool(css) and ".item .pic" in css)
print("4. products folder exists:          ", os.path.isdir(os.path.join(BASE, "static", "images", "products")))
print()

with app.app_context():
    found = 0
    products = Product.query.order_by(Product.name).all()
    for p in products:
        rel = os.path.join("static", "images", "products", slug(p.name) + ".jpg")
        path = os.path.join(BASE, rel)
        ok = os.path.exists(path) and os.path.getsize(path) > 0
        found += ok
        print(("OK       " if ok else "MISSING  ") + rel)
    print(f"\n{found} of {len(products)} product photos found.")