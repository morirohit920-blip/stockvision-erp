from flask import Flask
from db import get_db
from blueprints.dashboard import dashboard_bp
from blueprints.inventory import inventory_bp
from blueprints.sales import sales_bp
from blueprints.purchases import purchases_bp
from blueprints.partners import partners_bp
from blueprints.insights import insights_bp
from blueprints.analytics import analytics_bp
from blueprints.reports import reports_bp
from blueprints.notifications import notifications_bp
from blueprints.settings import settings_bp

app = Flask(__name__)
app.secret_key = "stockvision-erp-secret"

app.register_blueprint(dashboard_bp)
app.register_blueprint(inventory_bp, url_prefix="/inventory")
app.register_blueprint(sales_bp, url_prefix="/sales")
app.register_blueprint(purchases_bp, url_prefix="/purchases")
app.register_blueprint(partners_bp)
app.register_blueprint(insights_bp, url_prefix="/insights")
app.register_blueprint(analytics_bp, url_prefix="/analytics")
app.register_blueprint(reports_bp, url_prefix="/reports")
app.register_blueprint(notifications_bp, url_prefix="/notifications")
app.register_blueprint(settings_bp, url_prefix="/settings")


@app.template_filter("inr")
def inr(value):
    try:
        return "₹{:,.2f}".format(float(value or 0))
    except (TypeError, ValueError):
        return "₹0.00"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
