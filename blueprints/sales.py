from datetime import datetime
from bson import ObjectId
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import get_db

sales_bp = Blueprint("sales", __name__)


def next_invoice_no(db):
    count = db.sales.count_documents({})
    return f"INV-{count + 1:05d}"


@sales_bp.route("/new", methods=["GET", "POST"])
def new_sale():
    db = get_db()
    if request.method == "POST":
        product_ids = request.form.getlist("product_id[]")
        qtys = request.form.getlist("qty[]")
        items, total = [], 0.0
        for pid, qty in zip(product_ids, qtys):
            if not pid or not qty:
                continue
            product = db.products.find_one({"_id": ObjectId(pid)})
            if not product:
                continue
            qty = int(qty)
            price = product.get("sell_price", 0)
            items.append({"product_id": pid, "name": product["name"], "qty": qty,
                          "price": price, "cost_price": product.get("cost_price", 0),
                          "subtotal": qty * price})
            total += qty * price
            db.products.update_one({"_id": ObjectId(pid)}, {"$inc": {"stock": -qty}})
            db.stock_movements.insert_one({"product_id": pid, "product_name": product["name"],
                                           "type": "out", "qty": qty, "reason": "Sale",
                                           "date": datetime.utcnow()})
        if not items:
            flash("Add at least one product to the sale.", "danger")
            return redirect(url_for("sales.new_sale"))
        customer_id = request.form.get("customer_id")
        customer = db.customers.find_one({"_id": ObjectId(customer_id)}) if customer_id else None
        db.sales.insert_one({"invoice_no": next_invoice_no(db), "items": items, "total": total,
                             "customer_id": customer_id or None,
                             "customer_name": customer["name"] if customer else "Walk-in",
                             "payment_method": request.form.get("payment_method", "Cash"),
                             "date": datetime.utcnow()})
        flash("Sale recorded successfully.", "success")
        return redirect(url_for("sales.history"))
    products = list(db.products.find({"stock": {"$gt": 0}}).sort("name", 1))
    customers = list(db.customers.find().sort("name", 1))
    return render_template("sales/new_sale.html", products=products, customers=customers)


@sales_bp.route("/history")
def history():
    sales = list(get_db().sales.find().sort("date", -1).limit(300))
    return render_template("sales/history.html", sales=sales)


@sales_bp.route("/invoices")
def invoices():
    sales = list(get_db().sales.find().sort("date", -1).limit(300))
    return render_template("sales/invoices.html", sales=sales)


@sales_bp.route("/invoices/<sid>")
def invoice_detail(sid):
    db = get_db()
    sale = db.sales.find_one({"_id": ObjectId(sid)})
    if not sale:
        flash("Invoice not found.", "danger")
        return redirect(url_for("sales.invoices"))
    settings = db.settings.find_one({"_id": "business"}) or {}
    return render_template("sales/invoice_detail.html", sale=sale, business=settings)
