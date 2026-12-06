import random
from datetime import datetime, timedelta

from app import app, db, Product, Order, OrderItem

with app.app_context():
    products = Product.query.all()
    for d in range(29, 0, -1):
        for _ in range(random.randint(3, 8)):
            when = datetime.now() - timedelta(days=d, hours=random.randint(0, 8))
            order = Order(
                payment_method=random.choice(["Cash", "UPI", "Card"]),
                created_at=when,
            )
            subtotal = 0
            for p in random.sample(products, random.randint(1, 3)):
                qty = random.randint(1, 4)
                amount = p.price * qty
                subtotal += amount
                order.items.append(
                    OrderItem(product_id=p.id, name=p.name, price=p.price, qty=qty, amount=amount)
                )
            order.subtotal = subtotal
            order.total = subtotal
            db.session.add(order)
            db.session.flush()
            order.invoice_no = f"INV-{order.id:04d}"
    db.session.commit()
    print("Demo bills added")