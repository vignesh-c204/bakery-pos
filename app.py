from datetime import datetime, timedelta

from flask import Flask, jsonify, redirect, render_template, request, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///bakery.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "change-this-secret-before-deploying"
db = SQLAlchemy(app)


# ---------- Sample data ----------
class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), default="Other")
    amount = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "_id": str(self.id),
            "title": self.title,
            "category": self.category,
            "amount": self.amount,
            "createdAt": self.created_at.isoformat(),
        }


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), default="cashier")  # admin or cashier
    password_hash = db.Column(db.String(255), nullable=False)




def seed_users():
    if User.query.count() > 0:
        return
    db.session.add(
        User(
            username="admin",
            name="Admin",
            role="admin",
            password_hash=generate_password_hash("admin123"),
        )
    )
    db.session.add(
        User(
            username="cashier",
            name="Cashier",
            role="cashier",
            password_hash=generate_password_hash("cashier123"),
        )
    )
    db.session.commit()
    print("Default users created")

def seed_juices():
    juices = [
        ("Orange Juice", 50, "🍊", 40),
        ("Watermelon Juice", 40, "🍉", 40),
        ("Mosambi Juice", 50, "🍋", 40),
        ("Pineapple Juice", 50, "🍍", 40),
        ("Mango Juice", 60, "🥭", 40),
        ("Grape Juice", 50, "🍇", 40),
        ("Pomegranate Juice", 70, "🍎", 30),
        ("Lemon Juice", 25, "🍹", 60),
    ]
    added = 0
    for name, price, emoji, stock in juices:
        if not Product.query.filter_by(name=name).first():
            db.session.add(
                Product(
                    name=name,
                    price=price,
                    category="Fresh Juices",
                    emoji=emoji,
                    stock=stock,
                )
            )
            added += 1
    if added:
        db.session.commit()
        print(f"{added} fresh juices added")

  


    # ---------- Website page ----------
# ---------- Login and permissions ----------
@app.before_request
def check_login():
    path = request.path
    if path in ("/", "/login", "/api/login", "/api/menu") or path.startswith("/static/"):
        return None

    if "user_id" not in session:
        if path.startswith("/api/"):
            return jsonify({"message": "Please log in"}), 401
        return redirect("/login")

    # Only the admin may do these
    admin_only = (
        (path == "/api/products" and request.method == "POST")
        or (path.startswith("/api/products/") and request.method == "PUT")
        or path == "/api/orders/summary"
        or path.startswith("/api/expenses")
        or path == "/api/reports"
        or (path.startswith("/api/orders/") and request.method == "POST")
        or (path == "/api/orders" and request.method == "GET")
    )
    if admin_only and session.get("role") != "admin":
        return jsonify({"message": "Admin access only"}), 403
    return None


@app.route("/login")
def login_page():
    if "user_id" in session:
        return redirect("/pos")
    return render_template("login.html")


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))

    user = User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"message": "Wrong username or password"}), 401

    session.clear()
    session["user_id"] = user.id
    session["role"] = user.role
    session["name"] = user.name
    return jsonify({"name": user.name, "role": user.role})


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


@app.route("/api/me", methods=["GET"])
def me():
    return jsonify({"name": session.get("name"), "role": session.get("role")})



# ---------- Database tables ----------
class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    emoji = db.Column(db.String(10), default="🍽️")
    stock = db.Column(db.Integer, default=0)
    low_stock_limit = db.Column(db.Integer, default=10)
    active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "_id": str(self.id),
            "name": self.name,
            "price": self.price,
            "category": self.category,
            "emoji": self.emoji,
            "stock": self.stock,
            "lowStockLimit": self.low_stock_limit,
            "active": self.active,
        }


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    invoice_no = db.Column(db.String(20), unique=True)
    subtotal = db.Column(db.Float, default=0)
    discount = db.Column(db.Float, default=0)
    tax = db.Column(db.Float, default=0)
    total = db.Column(db.Float, default=0)
    payment_method = db.Column(db.String(20), default="Cash")
    status = db.Column(db.String(20), default="paid")
    created_at = db.Column(db.DateTime, default=datetime.now)
    items = db.relationship(
        "OrderItem", backref="order", cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "_id": str(self.id),
            "invoiceNo": self.invoice_no,
            "items": [i.to_dict() for i in self.items],
            "subtotal": self.subtotal,
            "discount": self.discount,
            "tax": self.tax,
            "total": self.total,
            "paymentMethod": self.payment_method,
            "status": self.status,
            "createdAt": self.created_at.isoformat(),
        }


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer)
    name = db.Column(db.String(100))
    price = db.Column(db.Float)
    qty = db.Column(db.Integer)
    amount = db.Column(db.Float)

    def to_dict(self):
        return {
            "name": self.name,
            "price": self.price,
            "qty": self.qty,
            "amount": self.amount,
        }


# ---------- Sample data ----------
def seed():
    if Product.query.count() > 0:
        return
    samples = [
        ("Veg Puff", 20, "Bakery", "🥐", 50),
        ("Egg Puff", 25, "Bakery", "🥚", 50),
        ("Samosa", 15, "Snacks", "🥟", 50),
        ("Sandwich", 60, "Snacks", "🥪", 30),
        ("Burger", 80, "Snacks", "🍔", 30),
        ("Tea", 15, "Beverages", "🍵", 100),
        ("Coffee", 25, "Beverages", "☕", 100),
        ("Fresh Juice", 50, "Beverages", "🧃", 40),
    ]
    for name, price, category, emoji, stock in samples:
        db.session.add(
            Product(name=name, price=price, category=category, emoji=emoji, stock=stock)
        )
    db.session.commit()
    print("Sample products added")


# ---------- Website page ----------
@app.route("/")
def home():
    return render_template("home.html")


@app.route("/pos")
def pos():
    return render_template("index.html")


# Public menu for the home page (no prices of stock or cost, only what customers see)
@app.route("/api/menu", methods=["GET"])
def public_menu():
    products = (
        Product.query.filter(Product.active.is_(True), Product.stock > 0)
        .order_by(Product.category, Product.name)
        .all()
    )
    return jsonify(
        [
            {"name": p.name, "price": p.price, "category": p.category, "emoji": p.emoji}
            for p in products
        ]
    )


# ---------- Products API ----------
@app.route("/api/products", methods=["GET"])
def get_products():
    products = (
        Product.query.filter_by(active=True)
        .order_by(Product.category, Product.name)
        .all()
    )
    return jsonify([p.to_dict() for p in products])


@app.route("/api/products", methods=["POST"])
def add_product():
    data = request.get_json(silent=True) or {}
    try:
        name = str(data.get("name", "")).strip()
        category = str(data.get("category", "")).strip()
        price = float(data.get("price"))
        stock = int(data.get("stock", 0))
        if not name or not category or price < 0 or stock < 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"message": "Please enter valid product details"}), 400

    product = Product(
        name=name,
        price=price,
        category=category,
        emoji=(data.get("emoji") or "🍽️"),
        stock=stock,
    )
    db.session.add(product)
    db.session.commit()
    return jsonify(product.to_dict()), 201


@app.route("/api/products/<int:product_id>/stock", methods=["PUT"])
def add_stock(product_id):
    data = request.get_json(silent=True) or {}
    try:
        add = int(data.get("add"))
        if add < 1:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"message": "Enter a valid quantity"}), 400

    product = db.session.get(Product, product_id)
    if not product:
        return jsonify({"message": "Product not found"}), 404
    product.stock += add
    db.session.commit()
    return jsonify(product.to_dict())


# ---------- Orders API ----------
@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return jsonify({"message": "Cart is empty"}), 400

    try:
        order = Order(
            payment_method=data.get("paymentMethod", "Cash"),
        )
        subtotal = 0
        for item in items:
            qty = int(item.get("qty", 0))
            if qty < 1:
                raise ValueError("Invalid quantity")

            product = db.session.get(Product, int(item.get("productId")))
            if not product or not product.active or product.stock < qty:
                raise ValueError("Not enough stock for one of the items")

            # Price comes from the database, not from the browser
            product.stock -= qty
            amount = product.price * qty
            subtotal += amount
            order.items.append(
                OrderItem(
                    product_id=product.id,
                    name=product.name,
                    price=product.price,
                    qty=qty,
                    amount=amount,
                )
            )

        discount = min(max(float(data.get("discount") or 0), 0), subtotal)
        tax = max(float(data.get("tax") or 0), 0)
        order.subtotal = subtotal
        order.discount = discount
        order.tax = tax
        order.total = subtotal - discount + tax

        db.session.add(order)
        db.session.flush()  # gives the order its number
        order.invoice_no = f"INV-{order.id:04d}"
        db.session.commit()
        return jsonify(order.to_dict()), 201
    except (ValueError, TypeError) as err:
        db.session.rollback()  # stock is restored automatically
        return jsonify({"message": str(err) or "Invalid bill data"}), 400


@app.route("/api/orders/summary", methods=["GET"])
def summary():
    start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    todays = Order.query.filter(
        Order.created_at >= start, Order.status == "paid"
    ).all()
    sales = sum(o.total for o in todays)
    bills = len(todays)
    expenses = sum(
        e.amount for e in Expense.query.filter(Expense.created_at >= start).all()
    )
    low_stock = Product.query.filter(
        Product.active.is_(True), Product.stock <= Product.low_stock_limit
    ).count()
    return jsonify(
        {
            "sales": sales,
            "bills": bills,
            "avg": sales / bills if bills else 0,
            "lowStock": low_stock,
            "expenses": expenses,
            "profit": sales - expenses,
        }
    )


@app.route("/api/orders", methods=["GET"])
def recent_orders():
    orders = Order.query.order_by(Order.created_at.desc()).limit(20).all()
    return jsonify([o.to_dict() for o in orders])


# ---------- Reports ----------
@app.route("/api/reports", methods=["GET"])
def reports():
    try:
        days = int(request.args.get("days", 7))
    except ValueError:
        days = 7
    days = min(max(days, 1), 365)

    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start = today - timedelta(days=days - 1)
    monthly = days > 90  # long ranges are grouped by month

    def key(d):
        return d.strftime("%Y-%m") if monthly else d.strftime("%Y-%m-%d")

    # Ordered list of day (or month) keys
    keys = []
    d = start
    while d <= today:
        k = key(d)
        if k not in keys:
            keys.append(k)
        d += timedelta(days=1)

    sales = {k: 0 for k in keys}
    spent = {k: 0 for k in keys}
    top = {}
    payments = {}

    orders = Order.query.filter(
        Order.created_at >= start, Order.status == "paid"
    ).all()
    for o in orders:
        sales[key(o.created_at)] += o.total
        payments[o.payment_method] = payments.get(o.payment_method, 0) + o.total
        for item in o.items:
            row = top.setdefault(item.name, {"name": item.name, "qty": 0, "amount": 0})
            row["qty"] += item.qty
            row["amount"] += item.amount

    for e in Expense.query.filter(Expense.created_at >= start).all():
        spent[key(e.created_at)] += e.amount

    labels = [
        datetime.strptime(k, "%Y-%m").strftime("%b %Y")
        if monthly
        else datetime.strptime(k, "%Y-%m-%d").strftime("%d %b")
        for k in keys
    ]
    total_sales = sum(sales.values())
    total_spent = sum(spent.values())

    return jsonify(
        {
            "labels": labels,
            "sales": [sales[k] for k in keys],
            "expenses": [spent[k] for k in keys],
            "totals": {
                "sales": total_sales,
                "expenses": total_spent,
                "profit": total_sales - total_spent,
                "bills": len(orders),
            },
            "top": sorted(top.values(), key=lambda r: r["qty"], reverse=True)[:5],
            "payments": payments,
        }
    )

# ---------- Cancel a bill ----------
@app.route("/api/orders/<int:order_id>/cancel", methods=["POST"])
def cancel_order(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        return jsonify({"message": "Bill not found"}), 404
    if order.status == "cancelled":
        return jsonify({"message": "This bill is already cancelled"}), 400

    # Put the items back into stock
    for item in order.items:
        product = db.session.get(Product, item.product_id)
        if product:
            product.stock += item.qty

    order.status = "cancelled"
    db.session.commit()
    return jsonify(order.to_dict())


# ---------- Expenses API ----------
@app.route("/api/expenses", methods=["GET"])
def get_expenses():
    expenses = Expense.query.order_by(Expense.created_at.desc()).limit(50).all()
    return jsonify([e.to_dict() for e in expenses])


@app.route("/api/expenses", methods=["POST"])
def add_expense():
    data = request.get_json(silent=True) or {}
    try:
        title = str(data.get("title", "")).strip()
        category = str(data.get("category", "Other")).strip() or "Other"
        amount = float(data.get("amount"))
        if not title or amount <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"message": "Enter a title and an amount above 0"}), 400

    expense = Expense(title=title, category=category, amount=amount)
    db.session.add(expense)
    db.session.commit()
    return jsonify(expense.to_dict()), 201


@app.route("/api/expenses/<int:expense_id>", methods=["DELETE"])
def delete_expense(expense_id):
    expense = db.session.get(Expense, expense_id)
    if not expense:
        return jsonify({"message": "Expense not found"}), 404
    db.session.delete(expense)
    db.session.commit()
    return jsonify({"message": "Deleted"})


# ---------- Start ----------
with app.app_context():
    db.create_all()
    seed()
    seed_users()
    seed_juices()    
    
if __name__ == "__main__":
    app.run(debug=True)