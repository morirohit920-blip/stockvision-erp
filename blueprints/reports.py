import csv
import io
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, Response
from db import get_db

reports_bp = Blueprint("reports", __name__)


def csv_response(rows, header, filename):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header)
    writer.writerows(rows)
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={filename}"})


def date_filter():
    days = int(request.args.get("days", 30))
    return datetime.utcnow() - timedelta(days=days), days


@reports_bp.route("/inventory")
def inventory():
    products = list(get_db().products.find().sort("name", 1))
    if request.args.get("export") == "csv":
        rows = [[p.get("name"), p.get("sku"), p.get("category"), p.get("brand"),
                 p.get("stock"), p.get("cost_price"), p.get("sell_price"),
                 round(p.get("stock", 0) * p.get("cost_price", 0), 2)] for p in products]
        return csv_response(rows, ["Name", "SKU", "Category", "Brand", "Stock", "Cost", "Price", "Value"],
                            "inventory_report.csv")
    total_value = sum(p.get("stock", 0) * p.get("cost_price", 0) for p in products)
    return render_template("reports/inventory.html", products=products, total_value=total_value)


@reports_bp.route("/sales")
def sales():
    since, days = date_filter()
    sales = list(get_db().sales.find({"date": {"$gte": since}}).sort("date", -1))
    if request.args.get("export") == "csv":
        rows = [[s.get("invoice_no"), s.get("date").strftime("%Y-%m-%d %H:%M") if s.get("date") else "",
                 s.get("customer_name"), s.get("payment_method"),
                 len(s.get("items", [])), round(s.get("total", 0), 2)] for s in sales]
        return csv_response(rows, ["Invoice", "Date", "Customer", "Payment", "Items", "Total"],
                            "sales_report.csv")
    total = sum(s.get("total", 0) for s in sales)
    return render_template("reports/sales.html", sales=sales, total=total, days=days)


@reports_bp.route("/purchases")
def purchases():
    since, days = date_filter()
    purchases = list(get_db().purchases.find({"date": {"$gte": since}}).sort("date", -1))
    if request.args.get("export") == "csv":
        rows = [[p.get("date").strftime("%Y-%m-%d %H:%M") if p.get("date") else "",
                 p.get("supplier_name"), p.get("status"),
                 len(p.get("items", [])), round(p.get("total", 0), 2)] for p in purchases]
        return csv_response(rows, ["Date", "Supplier", "Status", "Items", "Total"],
                            "purchase_report.csv")
    total = sum(p.get("total", 0) for p in purchases)
    return render_template("reports/purchases.html", purchases=purchases, total=total, days=days)


@reports_bp.route("/forecast")
def forecast():
    from blueprints.insights import weekly_sales_by_product
    db = get_db()
    products = {str(p["_id"]): p for p in db.products.find()}
    weekly = weekly_sales_by_product(db)
    rows = []
    for pid, series in weekly.items():
        p = products.get(pid)
        if not p:
            continue
        avg = sum(series[-4:]) / 4.0
        rows.append({"product": p, "avg_weekly": round(avg, 1),
                     "forecast_4w": round(avg * 4), "stock": p.get("stock", 0)})
    rows.sort(key=lambda r: -r["avg_weekly"])
    if request.args.get("export") == "csv":
        data = [[r["product"]["name"], r["avg_weekly"], r["forecast_4w"], r["stock"]] for r in rows]
        return csv_response(data, ["Product", "Avg Weekly Sales", "4-Week Forecast", "Current Stock"],
                            "forecast_report.csv")
    return render_template("reports/forecast.html", rows=rows)
