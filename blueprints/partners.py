from datetime import datetime
from bson import ObjectId
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import get_db

partners_bp = Blueprint("partners", __name__)


@partners_bp.route("/customers")
def customers():
    db = get_db()
    items = list(db.customers.find().sort("name", 1))
    for c in items:
        sales = list(db.sales.find({"customer_id": str(c["_id"])}))
        c["orders"] = len(sales)
        c["spent"] = sum(s.get("total", 0) for s in sales)
    return render_template("partners/customers.html", customers=items)


@partners_bp.route("/customers/add", methods=["GET", "POST"])
def add_customer():
    if request.method == "POST":
        get_db().customers.insert_one({"name": request.form["name"],
                                       "phone": request.form.get("phone", ""),
                                       "email": request.form.get("email", ""),
                                       "address": request.form.get("address", ""),
                                       "created_at": datetime.utcnow()})
        flash("Customer added.", "success")
        return redirect(url_for("partners.customers"))
    return render_template("partners/customer_form.html", customer=None)


@partners_bp.route("/customers/<cid>/edit", methods=["GET", "POST"])
def edit_customer(cid):
    db = get_db()
    customer = db.customers.find_one({"_id": ObjectId(cid)})
    if not customer:
        flash("Customer not found.", "danger")
        return redirect(url_for("partners.customers"))
    if request.method == "POST":
        db.customers.update_one({"_id": ObjectId(cid)}, {"$set": {
            "name": request.form["name"], "phone": request.form.get("phone", ""),
            "email": request.form.get("email", ""), "address": request.form.get("address", "")}})
        flash("Customer updated.", "success")
        return redirect(url_for("partners.customers"))
    return render_template("partners/customer_form.html", customer=customer)


@partners_bp.route("/customers/<cid>")
def customer_detail(cid):
    db = get_db()
    customer = db.customers.find_one({"_id": ObjectId(cid)})
    if not customer:
        flash("Customer not found.", "danger")
        return redirect(url_for("partners.customers"))
    sales = list(db.sales.find({"customer_id": cid}).sort("date", -1))
    total_spent = sum(s.get("total", 0) for s in sales)
    avg_order = total_spent / len(sales) if sales else 0
    tier = "Gold" if total_spent > 50000 else "Silver" if total_spent > 15000 else "Bronze"
    return render_template("partners/customer_detail.html", customer=customer, sales=sales[:20],
                           total_spent=total_spent, avg_order=avg_order, tier=tier,
                           order_count=len(sales))


@partners_bp.route("/suppliers")
def suppliers():
    db = get_db()
    items = list(db.suppliers.find().sort("name", 1))
    for s in items:
        purchases = list(db.purchases.find({"supplier_id": str(s["_id"])}))
        s["orders"] = len(purchases)
        s["spent"] = sum(p.get("total", 0) for p in purchases)
    return render_template("partners/suppliers.html", suppliers=items)


@partners_bp.route("/suppliers/add", methods=["GET", "POST"])
def add_supplier():
    if request.method == "POST":
        get_db().suppliers.insert_one({"name": request.form["name"],
                                       "phone": request.form.get("phone", ""),
                                       "email": request.form.get("email", ""),
                                       "address": request.form.get("address", ""),
                                       "created_at": datetime.utcnow()})
        flash("Supplier added.", "success")
        return redirect(url_for("partners.suppliers"))
    return render_template("partners/supplier_form.html", supplier=None)


@partners_bp.route("/suppliers/<sid>/edit", methods=["GET", "POST"])
def edit_supplier(sid):
    db = get_db()
    supplier = db.suppliers.find_one({"_id": ObjectId(sid)})
    if not supplier:
        flash("Supplier not found.", "danger")
        return redirect(url_for("partners.suppliers"))
    if request.method == "POST":
        db.suppliers.update_one({"_id": ObjectId(sid)}, {"$set": {
            "name": request.form["name"], "phone": request.form.get("phone", ""),
            "email": request.form.get("email", ""), "address": request.form.get("address", "")}})
        flash("Supplier updated.", "success")
        return redirect(url_for("partners.suppliers"))
    return render_template("partners/supplier_form.html", supplier=supplier)


@partners_bp.route("/suppliers/<sid>")
def supplier_detail(sid):
    db = get_db()
    supplier = db.suppliers.find_one({"_id": ObjectId(sid)})
    if not supplier:
        flash("Supplier not found.", "danger")
        return redirect(url_for("partners.suppliers"))
    purchases = list(db.purchases.find({"supplier_id": sid}).sort("date", -1))
    total_spent = sum(p.get("total", 0) for p in purchases)
    received = len([p for p in purchases if p.get("status") == "received"])
    delivery_rate = round(received / len(purchases) * 100) if purchases else 100
    score = min(100, int(delivery_rate * 0.7 + min(len(purchases), 30)))
    return render_template("partners/supplier_detail.html", supplier=supplier,
                           purchases=purchases[:20], total_spent=total_spent,
                           delivery_rate=delivery_rate, score=score,
                           order_count=len(purchases))
