import json
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from db import get_db

settings_bp = Blueprint("settings", __name__)

DEFAULTS = {"_id": "business", "name": "StockVision ERP", "tagline": "Smart Inventory Forecasting & Business Intelligence Platform",
            "email": "", "phone": "", "address": "", "gstin": "", "tax_rate": 18.0,
            "invoice_prefix": "INV", "invoice_footer": "Thank you for your business!",
            "currency": "INR"}


@settings_bp.route("/", methods=["GET", "POST"])
def index():
    db = get_db()
    if request.method == "POST":
        data = {k: request.form.get(k, DEFAULTS.get(k, "")) for k in DEFAULTS if k != "_id"}
        data["tax_rate"] = float(request.form.get("tax_rate", 18) or 18)
        db.settings.update_one({"_id": "business"}, {"$set": data}, upsert=True)
        flash("Settings saved.", "success")
        return redirect(url_for("settings.index"))
    business = db.settings.find_one({"_id": "business"}) or DEFAULTS
    users = list(db.users.find())
    return render_template("settings.html", business=business, users=users)


@settings_bp.route("/backup")
def backup():
    db = get_db()
    dump = {}
    for coll in ["products", "customers", "suppliers", "sales", "purchases", "settings"]:
        docs = []
        for d in db[coll].find():
            d["_id"] = str(d["_id"])
            for k, v in d.items():
                if isinstance(v, datetime):
                    d[k] = v.isoformat()
            docs.append(d)
        dump[coll] = docs
    return Response(json.dumps(dump, indent=2, default=str), mimetype="application/json",
                    headers={"Content-Disposition": "attachment; filename=stockvision_backup.json"})
