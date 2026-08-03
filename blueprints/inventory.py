from datetime import datetime
from bson import ObjectId
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import get_db

inventory_bp = Blueprint("inventory", __name__)


@inventory_bp.route("/products")
def products():
    db = get_db()
    items = list(db.products.find().sort("name", 1))
    categories = sorted({p.get("category", "") for p in items if p.get("category")})
    return render_template("inventory/products.html", products=items, categories=categories)


@inventory_bp.route("/products/add", methods=["GET", "POST"])
def add_product():
    db = get_db()
    if request.method == "POST":
        db.products.insert_one({
            "name": request.form["name"],
            "sku": request.form.get("sku", ""),
            "category": request.form.get("category", ""),
            "brand": request.form.get("brand", ""),
            "cost_price": float(request.form.get("cost_price", 0) or 0),
            "sell_price": float(request.form.get("sell_price", 0) or 0),
            "stock": int(request.form.get("stock", 0) or 0),
            "reorder_level": int(request.form.get("reorder_level", 10) or 10),
            "image_url": request.form.get("image_url", ""),
            "created_at": datetime.utcnow(),
        })
        flash("Product added successfully.", "success")
        return redirect(url_for("inventory.products"))
    categories = db.products.distinct("category")
    brands = db.products.distinct("brand")
    return render_template("inventory/product_form.html", product=None, categories=categories, brands=brands)


@inventory_bp.route("/products/<pid>/edit", methods=["GET", "POST"])
def edit_product(pid):
    db = get_db()
    product = db.products.find_one({"_id": ObjectId(pid)})
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("inventory.products"))
    if request.method == "POST":
        db.products.update_one({"_id": ObjectId(pid)}, {"$set": {
            "name": request.form["name"],
            "sku": request.form.get("sku", ""),
            "category": request.form.get("category", ""),
            "brand": request.form.get("brand", ""),
            "cost_price": float(request.form.get("cost_price", 0) or 0),
            "sell_price": float(request.form.get("sell_price", 0) or 0),
            "stock": int(request.form.get("stock", 0) or 0),
            "reorder_level": int(request.form.get("reorder_level", 10) or 10),
            "image_url": request.form.get("image_url", ""),
        }})
        flash("Product updated.", "success")
        return redirect(url_for("inventory.products"))
    categories = db.products.distinct("category")
    brands = db.products.distinct("brand")
    return render_template("inventory/product_form.html", product=product, categories=categories, brands=brands)


@inventory_bp.route("/products/<pid>/delete", methods=["POST"])
def delete_product(pid):
    get_db().products.delete_one({"_id": ObjectId(pid)})
    flash("Product deleted.", "warning")
    return redirect(url_for("inventory.products"))


@inventory_bp.route("/products/<pid>")
def product_detail(pid):
    db = get_db()
    product = db.products.find_one({"_id": ObjectId(pid)})
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("inventory.products"))
    sales = list(db.sales.find({"items.product_id": pid}).sort("date", -1))
    history = []
    total_sold = 0
    for s in sales:
        for i in s.get("items", []):
            if i.get("product_id") == pid:
                history.append({"date": s.get("date"), "invoice": s.get("invoice_no"),
                                "qty": i.get("qty", 0), "price": i.get("price", 0),
                                "customer": s.get("customer_name", "Walk-in")})
                total_sold += i.get("qty", 0)
    movements = list(db.stock_movements.find({"product_id": pid}).sort("date", -1).limit(20))
    avg_weekly = round(total_sold / 12.0, 1)
    weeks_left = round(product.get("stock", 0) / avg_weekly, 1) if avg_weekly else None
    return render_template("inventory/product_detail.html", product=product, history=history[:20],
                           total_sold=total_sold, movements=movements,
                           avg_weekly=avg_weekly, weeks_left=weeks_left)


@inventory_bp.route("/categories")
def categories():
    db = get_db()
    pipeline = [{"$group": {"_id": "$category", "count": {"$sum": 1},
                            "stock": {"$sum": "$stock"},
                            "value": {"$sum": {"$multiply": ["$stock", "$cost_price"]}}}},
                {"$sort": {"_id": 1}}]
    cats = list(db.products.aggregate(pipeline))
    return render_template("inventory/categories.html", categories=cats)


@inventory_bp.route("/brands")
def brands():
    db = get_db()
    pipeline = [{"$group": {"_id": "$brand", "count": {"$sum": 1},
                            "stock": {"$sum": "$stock"},
                            "value": {"$sum": {"$multiply": ["$stock", "$cost_price"]}}}},
                {"$sort": {"_id": 1}}]
    items = list(db.products.aggregate(pipeline))
    return render_template("inventory/brands.html", brands=items)


@inventory_bp.route("/stock-levels")
def stock_levels():
    db = get_db()
    products = list(db.products.find().sort("stock", 1))
    for p in products:
        if p.get("stock", 0) <= 0:
            p["status"] = "out"
        elif p.get("stock", 0) <= p.get("reorder_level", 10):
            p["status"] = "low"
        else:
            p["status"] = "ok"
    return render_template("inventory/stock_levels.html", products=products)


@inventory_bp.route("/stock-movement")
def stock_movement():
    db = get_db()
    movements = list(db.stock_movements.find().sort("date", -1).limit(200))
    return render_template("inventory/stock_movement.html", movements=movements)
