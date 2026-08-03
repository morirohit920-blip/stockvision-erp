# StockVision ERP

Smart Inventory Forecasting & Business Intelligence Platform — a premium, orange-themed ERP built with Flask + MongoDB, Bootstrap 5, Bootstrap Icons, Chart.js, and the Poppins font.

## Features

- **Dashboard** — KPI cards (revenue, profit, inventory value, low/dead stock, forecast accuracy), Smart Command Center with business & inventory health scores, sales trend chart, top sellers, low-stock & reorder alerts.
- **Inventory** — products (CRUD, image preview, detail page with sales history, forecast summary & inventory timeline), categories, brands, stock levels, stock movement log.
- **Sales** — POS-style new sale form, sales history, invoices with print/PDF.
- **Purchases** — new purchase, purchase history with pending/received status.
- **Customers & Suppliers** — profiles with analytics, loyalty tiers, supplier score and delivery performance.
- **Smart Insights** — demand forecast, reorder suggestions, inventory health, dead stock, overstock, ABC analysis, seasonal trends, business suggestions.
- **Analytics** — sales, profit and inventory analytics with Chart.js.
- **Reports** — inventory / sales / purchase / forecast reports with filters, CSV (Excel) export and print (PDF).
- **Notifications** — categorized notification center.
- **Settings** — business profile, tax & invoice settings, theme, users, JSON backup download.
- **Dark mode** — full dark theme, preference persisted in localStorage.
- **Responsive** — collapsible sidebar, mobile-friendly tables, charts and forms.

## Run

```bash
pip install -r requirements.txt

# MongoDB must be running on localhost:27017 (or set MONGO_URI)
# e.g. docker run -d --name mongo -p 27017:27017 mongo:6

python seed.py     # optional: load demo data
python app.py      # http://localhost:5000
```
