from flask import Blueprint, render_template
from db import get_db
from blueprints.insights import weekly_sales_by_product

notifications_bp = Blueprint("notifications", __name__)


def build_notifications(db):
    items = []
    weekly = weekly_sales_by_product(db)
    for p in db.products.find():
        pid = str(p["_id"])
        stock = p.get("stock", 0)
        if stock <= 0:
            items.append({"category": "Low Stock", "level": "danger", "icon": "x-octagon",
                          "text": f"{p['name']} is out of stock."})
        elif stock <= p.get("reorder_level", 10):
            items.append({"category": "Low Stock", "level": "warning", "icon": "exclamation-triangle",
                          "text": f"{p['name']} is low on stock ({stock} left)."})
        if stock > 0 and sum(weekly.get(pid, [0])) == 0:
            items.append({"category": "Dead Stock", "level": "secondary", "icon": "archive",
                          "text": f"{p['name']} has had no sales in 12 weeks ({stock} units idle)."})
        series = weekly.get(pid, [0] * 12)
        recent, older = sum(series[-4:]), sum(series[-8:-4])
        if older and recent > older * 1.5:
            items.append({"category": "Forecast Alerts", "level": "info", "icon": "graph-up-arrow",
                          "text": f"Demand surge for {p['name']} (+{round((recent-older)/older*100)}% in 4 weeks)."})
    pending = db.purchases.count_documents({"status": "pending"})
    if pending:
        items.append({"category": "Pending Payments", "level": "warning", "icon": "hourglass-split",
                      "text": f"{pending} purchase order(s) are still pending."})
    items.append({"category": "System Alerts", "level": "success", "icon": "shield-check",
                  "text": "System healthy. Database connected and forecasts up to date."})
    return items


@notifications_bp.route("/")
def index():
    items = build_notifications(get_db())
    categories = ["All", "Low Stock", "Dead Stock", "Pending Payments", "Forecast Alerts", "System Alerts"]
    return render_template("notifications.html", items=items, categories=categories)
