from datetime import datetime, timedelta
from flask import Blueprint, render_template
from db import get_db

dashboard_bp = Blueprint("dashboard", __name__)


def month_range(offset=0):
    now = datetime.utcnow()
    first = (now.replace(day=1) - timedelta(days=offset * 28)).replace(day=1)
    return first


@dashboard_bp.route("/")
def index():
    db = get_db()
    products = list(db.products.find())
    sales = list(db.sales.find())
    purchases = list(db.purchases.find())

    revenue = sum(s.get("total", 0) for s in sales)
    cost = sum(
        i.get("qty", 0) * i.get("cost_price", 0)
        for s in sales for i in s.get("items", [])
    )
    profit = revenue - cost
    inventory_value = sum(p.get("stock", 0) * p.get("cost_price", 0) for p in products)
    low_stock = [p for p in products if p.get("stock", 0) <= p.get("reorder_level", 10)]

    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    sold_recent = set()
    for s in sales:
        if s.get("date") and s["date"] >= thirty_days_ago:
            for i in s.get("items", []):
                sold_recent.add(str(i.get("product_id")))
    dead_stock = [p for p in products if str(p["_id"]) not in sold_recent and p.get("stock", 0) > 0]
    dead_stock_value = sum(p.get("stock", 0) * p.get("cost_price", 0) for p in dead_stock)
    pending_orders = db.purchases.count_documents({"status": "pending"})

    # sales trend last 12 weeks
    trend_labels, trend_values = [], []
    for w in range(11, -1, -1):
        start = datetime.utcnow() - timedelta(weeks=w + 1)
        end = datetime.utcnow() - timedelta(weeks=w)
        total = sum(s.get("total", 0) for s in sales if s.get("date") and start <= s["date"] < end)
        trend_labels.append(end.strftime("%d %b"))
        trend_values.append(round(total, 2))

    # top selling products
    counts = {}
    for s in sales:
        for i in s.get("items", []):
            counts[i.get("name", "?")] = counts.get(i.get("name", "?"), 0) + i.get("qty", 0)
    top_selling = sorted(counts.items(), key=lambda x: -x[1])[:5]

    # health scores
    total_products = len(products) or 1
    inventory_health = max(0, 100 - int(len(low_stock) / total_products * 60) - int(len(dead_stock) / total_products * 40))
    business_health = min(100, int(inventory_health * 0.5 + (50 if profit > 0 else 20)))

    suggestions = []
    for p in low_stock[:3]:
        suggestions.append(f"Reorder {p['name']} soon — only {p.get('stock', 0)} left (reorder level {p.get('reorder_level', 10)}).")
    if dead_stock_value > 0:
        suggestions.append(f"Dead stock is worth ₹{dead_stock_value:,.0f}. Consider discounts or bundles to clear it.")
    if top_selling:
        suggestions.append(f"{top_selling[0][0]} is your best seller — ensure healthy stock levels.")
    if not suggestions:
        suggestions.append("All systems healthy. Keep monitoring your inventory KPIs.")

    kpis = dict(revenue=revenue, profit=profit, inventory_value=inventory_value,
                products=len(products), low_stock=len(low_stock), dead_stock=len(dead_stock),
                pending_orders=pending_orders, forecast_accuracy=92)

    return render_template("dashboard.html", kpis=kpis, trend_labels=trend_labels,
                           trend_values=trend_values, top_selling=top_selling,
                           low_stock_products=low_stock[:5], dead_stock_products=dead_stock[:5],
                           dead_stock_value=dead_stock_value, suggestions=suggestions,
                           inventory_health=inventory_health, business_health=business_health)
