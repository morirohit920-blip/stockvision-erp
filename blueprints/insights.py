from datetime import datetime, timedelta
from flask import Blueprint, render_template
from db import get_db

insights_bp = Blueprint("insights", __name__)


def weekly_sales_by_product(db, weeks=12):
    """Return {product_id: [qty per week oldest->newest]} for the last `weeks` weeks."""
    now = datetime.utcnow()
    data = {}
    sales = list(db.sales.find({"date": {"$gte": now - timedelta(weeks=weeks)}}))
    for s in sales:
        idx = weeks - 1 - int((now - s["date"]).days / 7)
        if idx < 0 or idx >= weeks:
            continue
        for i in s.get("items", []):
            pid = i.get("product_id")
            data.setdefault(pid, [0] * weeks)[idx] += i.get("qty", 0)
    return data


@insights_bp.route("/forecast")
def forecast():
    db = get_db()
    products = {str(p["_id"]): p for p in db.products.find()}
    weekly = weekly_sales_by_product(db)
    rows = []
    for pid, series in weekly.items():
        p = products.get(pid)
        if not p:
            continue
        recent = sum(series[-4:]) / 4.0
        older = sum(series[-8:-4]) / 4.0
        trend = ((recent - older) / older * 100) if older else (100 if recent else 0)
        forecast_4w = round(recent * 4 * (1 + max(min(trend, 50), -50) / 200))
        rows.append({"product": p, "series": series, "avg_weekly": round(recent, 1),
                     "trend": round(trend, 1), "forecast_4w": forecast_4w})
    rows.sort(key=lambda r: -r["avg_weekly"])
    top = rows[:6]
    return render_template("insights/forecast.html", rows=rows, top=top,
                           week_labels=[f"W{i+1}" for i in range(12)])


@insights_bp.route("/reorder")
def reorder():
    db = get_db()
    weekly = weekly_sales_by_product(db)
    rows = []
    for p in db.products.find():
        pid = str(p["_id"])
        series = weekly.get(pid, [0] * 12)
        avg = sum(series[-4:]) / 4.0
        stock = p.get("stock", 0)
        days_left = round(stock / (avg / 7), 1) if avg else None
        if stock <= p.get("reorder_level", 10) or (days_left is not None and days_left < 14):
            qty = max(int(avg * 4) - stock, p.get("reorder_level", 10))
            rows.append({"product": p, "avg_weekly": round(avg, 1),
                         "days_left": days_left, "suggested_qty": qty})
    rows.sort(key=lambda r: (r["days_left"] if r["days_left"] is not None else 999))
    return render_template("insights/reorder.html", rows=rows)


@insights_bp.route("/health")
def health():
    db = get_db()
    products = list(db.products.find())
    total = len(products) or 1
    weekly = weekly_sales_by_product(db)
    low = [p for p in products if p.get("stock", 0) <= p.get("reorder_level", 10)]
    out = [p for p in products if p.get("stock", 0) <= 0]
    dead = [p for p in products if sum(weekly.get(str(p["_id"]), [0])) == 0 and p.get("stock", 0) > 0]
    healthy = total - len(set(map(lambda p: str(p["_id"]), low + dead)))
    score = max(0, 100 - int(len(low) / total * 50) - int(len(dead) / total * 30) - int(len(out) / total * 20))
    return render_template("insights/health.html", score=score, total=total,
                           low=len(low), out=len(out), dead=len(dead), healthy=max(healthy, 0))


@insights_bp.route("/dead-stock")
def dead_stock():
    db = get_db()
    weekly = weekly_sales_by_product(db)
    rows = []
    for p in db.products.find():
        if p.get("stock", 0) > 0 and sum(weekly.get(str(p["_id"]), [0])) == 0:
            rows.append({"product": p, "value": p.get("stock", 0) * p.get("cost_price", 0)})
    rows.sort(key=lambda r: -r["value"])
    total_value = sum(r["value"] for r in rows)
    return render_template("insights/dead_stock.html", rows=rows, total_value=total_value)


@insights_bp.route("/overstock")
def overstock():
    db = get_db()
    weekly = weekly_sales_by_product(db)
    rows = []
    for p in db.products.find():
        series = weekly.get(str(p["_id"]), [0] * 12)
        avg = sum(series[-4:]) / 4.0
        stock = p.get("stock", 0)
        weeks_cover = round(stock / avg, 1) if avg else None
        if (weeks_cover is not None and weeks_cover > 12) or (avg == 0 and stock > 50):
            rows.append({"product": p, "avg_weekly": round(avg, 1), "weeks_cover": weeks_cover,
                         "excess_value": stock * p.get("cost_price", 0)})
    rows.sort(key=lambda r: -r["excess_value"])
    return render_template("insights/overstock.html", rows=rows)


@insights_bp.route("/abc")
def abc():
    db = get_db()
    revenue = {}
    for s in db.sales.find():
        for i in s.get("items", []):
            revenue[i.get("product_id")] = revenue.get(i.get("product_id"), 0) + i.get("subtotal", i.get("qty", 0) * i.get("price", 0))
    products = {str(p["_id"]): p for p in db.products.find()}
    ranked = sorted(revenue.items(), key=lambda x: -x[1])
    total = sum(revenue.values()) or 1
    rows, cum = [], 0.0
    for pid, rev in ranked:
        p = products.get(pid)
        if not p:
            continue
        cum += rev
        pct = cum / total * 100
        cls = "A" if pct <= 70 else "B" if pct <= 90 else "C"
        rows.append({"product": p, "revenue": rev, "share": round(rev / total * 100, 1), "cls": cls})
    counts = {c: len([r for r in rows if r["cls"] == c]) for c in "ABC"}
    return render_template("insights/abc.html", rows=rows, counts=counts)


@insights_bp.route("/seasonal")
def seasonal():
    db = get_db()
    monthly = [0.0] * 12
    for s in db.sales.find():
        if s.get("date"):
            monthly[s["date"].month - 1] += s.get("total", 0)
    labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    peak = labels[monthly.index(max(monthly))] if any(monthly) else None
    return render_template("insights/seasonal.html", labels=labels,
                           values=[round(v, 2) for v in monthly], peak=peak)


@insights_bp.route("/suggestions")
def suggestions():
    db = get_db()
    weekly = weekly_sales_by_product(db)
    products = list(db.products.find())
    items = []
    for p in products:
        pid = str(p["_id"])
        series = weekly.get(pid, [0] * 12)
        recent, older = sum(series[-4:]), sum(series[-8:-4])
        if older and recent > older * 1.2:
            items.append({"type": "growth", "icon": "graph-up-arrow", "color": "success",
                          "text": f"{p['name']} demand increased by {round((recent-older)/older*100)}%. Consider stocking up."})
        if p.get("stock", 0) <= p.get("reorder_level", 10):
            avg = sum(series[-4:]) / 4.0
            days = round(p.get("stock", 0) / (avg / 7)) if avg else None
            when = f"within {days} days" if days else "soon"
            items.append({"type": "reorder", "icon": "arrow-repeat", "color": "warning",
                          "text": f"Reorder {p['name']} {when} — stock at {p.get('stock', 0)}."})
    dead_value = sum(p.get("stock", 0) * p.get("cost_price", 0) for p in products
                     if sum(weekly.get(str(p["_id"]), [0])) == 0 and p.get("stock", 0) > 0)
    if dead_value:
        items.append({"type": "dead", "icon": "exclamation-octagon", "color": "danger",
                      "text": f"Dead stock exceeds ₹{dead_value:,.0f}. Run clearance offers to free up capital."})
    if not items:
        items.append({"type": "ok", "icon": "check-circle", "color": "success",
                      "text": "No urgent actions needed. Business is running smoothly."})
    return render_template("insights/suggestions.html", items=items)
