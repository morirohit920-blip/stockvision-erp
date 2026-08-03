from datetime import datetime
from bson import ObjectId
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import get_db

purchases_bp = Blueprint("purchases", __name__)


@purchases_bp.route("/new", methods=["GET", "POST"])
def new_purchase():
    db = get_db()
    if request.method == "POST":
        product_ids = request.form.getlist("product_id[]")
        qtys = request.form.getlist("qty[]")
        costs = request.form.getlist("cost[]")
        items, total = [], 0.0
        for pid, qty, cost in zip(product_ids, qtys, costs):
            if not pid or not qty:
                continue
            product = db.products.find_one({"_id": ObjectId(pid)})
            if not product:
                continue
            qty = int(qty)
            cost = float(cost or product.get("cost_price", 0))
            items.append({"product_id": pid, "name": product["name"], "qty": qty,
                          "cost": cost, "subtotal": qty * cost})
            total += qty * cost
            db.products.update_one({"_id": ObjectId(pid)},
                                   {"$inc": {"stock": qty}, "$set": {"cost_price": cost}})
            db.stock_movements.insert_one({"product_id": pid, "product_name": product["name"],
                                           "type": "in", "qty": qty, "reason": "Purchase",
                                           "date": datetime.utcnow()})
        if not items:
            flash("Add at least one product to the purchase.", "danger")
            return redirect(url_for("purchases.new_purchase"))
        supplier_id = request.form.get("supplier_id")
        supplier = db.suppliers.find_one({"_id": ObjectId(supplier_id)}) if supplier_id else None
        db.purchases.insert_one({"items": items, "total": total,
                                 "supplier_id": supplier_id or None,
                                 "supplier_name": supplier["name"] if supplier else "Unknown",
                                 "status": request.form.get("status", "received"),
                                 "date": datetime.utcnow()})
        flash("Purchase recorded successfully.", "success")
        return redirect(url_for("purchases.history"))
    products = list(db.products.find().sort("name", 1))
    suppliers = list(db.suppliers.find().sort("name", 1))
    return render_template("purchases/new_purchase.html", products=products, suppliers=suppliers)


@purchases_bp.route("/history")
def history():
    purchases = list(get_db().purchases.find().sort("date", -1).limit(300))
    return render_template("purchases/history.html", purchases=purchases)
