from datetime import datetime, timedelta
from flask import Blueprint, render_template
from db import get_db

analytics_bp = Blueprint("analytics", __name__)


def daily_series(docs, days=30, key="total"):
    now = datetime.utcnow()
    labels, values = [], []
    for d in range(days - 1, -1, -1):
        start = (now - timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
        labels.append(start.strftime("%d %b"))
        values.append(round(sum(x.get(key, 0) for x in docs if x.get("date") and start <= x["date"] < end), 2))
    return labels, values


@analytics_bp.route("/sales")
def sales():
    db = get_db()
    docs = list(db.sales.find())
    labels, values = daily_series(docs)
    by_product = {}
    for s in docs:
        for i in s.get("items", []):
            by_product[i.get("name", "?")] = by_product.get(i.get("name", "?"), 0) + i.get("subtotal", 0)
    top = sorted(by_product.items(), key=lambda x: -x[1])[:8]
    by_payment = {}
    for s in docs:
        by_payment[s.get("payment_method", "Cash")] = by_payment.get(s.get("payment_method", "Cash"), 0) + s.get("total", 0)
    return render_template("analytics/sales.html", labels=labels, values=values,
                           top_labels=[t[0] for t in top], top_values=[round(t[1], 2) for t in top],
                           pay_labels=list(by_payment.keys()),
                           pay_values=[round(v, 2) for v in by_payment.values()],
                           total=sum(values), orders=len(docs))


@analytics_bp.route("/profit")
def profit():
    db = get_db()
    docs = list(db.sales.find())
    for s in docs:
        s["profit"] = s.get("total", 0) - sum(i.get("qty", 0) * i.get("cost_price", 0) for i in s.get("items", []))
    labels, revenue = daily_series(docs, key="total")
    _, profits = daily_series(docs, key="profit")
    total_rev, total_profit = sum(revenue), sum(profits)
    margin = round(total_profit / total_rev * 100, 1) if total_rev else 0
    return render_template("analytics/profit.html", labels=labels, revenue=revenue,
                           profits=profits, total_rev=total_rev, total_profit=total_profit,
                           margin=margin)


@analytics_bp.route("/inventory")
def inventory():
    db = get_db()
    products = list(db.products.find())
    by_cat = {}
    for p in products:
        c = p.get("category") or "Uncategorized"
        by_cat[c] = by_cat.get(c, 0) + p.get("stock", 0) * p.get("cost_price", 0)
    movements = list(db.stock_movements.find())
    now = datetime.utcnow()
    labels, ins, outs = [], [], []
    for d in range(29, -1, -1):
        start = (now - timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
        labels.append(start.strftime("%d %b"))
        ins.append(sum(m.get("qty", 0) for m in movements if m.get("type") == "in" and m.get("date") and start <= m["date"] < end))
        outs.append(sum(m.get("qty", 0) for m in movements if m.get("type") == "out" and m.get("date") and start <= m["date"] < end))
    total_value = sum(by_cat.values())
    return render_template("analytics/inventory.html", cat_labels=list(by_cat.keys()),
                           cat_values=[round(v, 2) for v in by_cat.values()],
                           labels=labels, ins=ins, outs=outs, total_value=total_value,
                           product_count=len(products))
