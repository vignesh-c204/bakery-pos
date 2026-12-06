# Bakery POS – Billing System

A point-of-sale billing web app for a bakery and travel-stop shop.
Cashiers create bills and print receipts; the admin manages products,
stock, expenses and sales reports. A public home page shows the live menu.

## Features
- Role-based login (admin and cashier)
- Billing screen with categories, search, cart, discount and tax
- Unique invoice numbers and a printable 80mm receipt
- Payment methods: Cash, UPI, Card
- Stock deducts automatically on every bill
- Cancel a bill and the stock is restored
- Products, stock alerts and expenses
- Dashboard with sales, expenses and profit
- Reports for 7 days, 30 days and 12 months with chart and top products
- Public home page with fresh juice menu, dark mode, mobile layout

## Tech stack
Python, Flask, Flask-SQLAlchemy, SQLite, HTML, CSS, JavaScript

## Run locally
1. `python -m venv venv`
2. `venv\Scripts\Activate.ps1`
3. `python -m pip install -r requirements.txt`
4. `python app.py`
5. Open http://127.0.0.1:5000

The first run creates the database, sample products, fresh juices and two
users (admin and cashier). Run `python set_password.py` to set your own
passwords before real use.

## Author
Vignesh C