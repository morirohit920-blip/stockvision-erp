"""Seed demo data for StockVision ERP."""
import random
from datetime import datetime, timedelta
from db import get_db

random.seed(42)
db = get_db()

for coll in ["products", "customers", "suppliers", "sales", "purchases", "stock_movements", "settings"]:
    db[coll].delete_many({})

PRODUCTS = [
    ("PVC Pipe 1in", "Plumbing", "Supreme", 120, 180, 140, 30),
    ("PVC Pipe 2in", "Plumbing", "Supreme", 190, 280, 90, 25),
    ("CPVC Elbow", "Plumbing", "Astral", 18, 32, 400, 100),
    ("LED Bulb 9W", "Electrical", "Philips", 65, 110, 25, 40),
    ("LED Bulb 12W", "Electrical", "Philips", 85, 140, 180, 40),
    ("Wire 1.5mm (90m)", "Electrical", "Havells", 1450, 1900, 35, 10),
    ("Wire 2.5mm (90m)", "Electrical", "Havells", 2100, 2750, 22, 8),
    ("MCB 16A", "Electrical", "Legrand", 160, 260, 60, 20),
    ("Ceiling Fan 1200mm", "Appliances", "Crompton", 1350, 1850, 14, 6),
    ("Exhaust Fan", "Appliances", "Bajaj", 750, 1100, 8, 5),
    ("Wall Paint 1L White", "Paint", "Asian Paints", 210, 320, 55, 15),
    ("Wall Paint 4L White", "Paint", "Asian Paints", 780, 1150, 30, 10),
    ("Primer 1L", "Paint", "Berger", 160, 250, 42, 12),
    ("Cement 50kg", "Building", "UltraTech", 340, 410, 120, 40),
    ("Wall Putty 20kg", "Building", "Birla", 520, 700, 26, 10),
    ("Door Hinge SS", "Hardware", "Godrej", 45, 85, 300, 60),
    ("Door Lock Set", "Hardware", "Godrej", 480, 750, 18, 8),
    ("Screws Box (500)", "Hardware", "Generic", 120, 200, 75, 20),
    ("Teflon Tape", "Plumbing", "Generic", 8, 15, 500, 100),
    ("Gate Valve 1in", "Plumbing", "Zoloto", 380, 560, 3, 10),
    ("Old Model Switch", "Electrical", "Anchor", 22, 40, 150, 20),
    ("Vintage Lamp Shade", "Appliances", "Generic", 260, 420, 40, 5),
]

pids = []
for name, cat, brand, cost, sell, stock, reorder in PRODUCTS:
    r = db.products.insert_one({"name": name, "sku": f"SKU-{len(pids)+1:04d}", "category": cat,
                                "brand": brand, "cost_price": float(cost), "sell_price": float(sell),
                                "stock": stock, "reorder_level": reorder, "image_url": "",
                                "created_at": datetime.utcnow() - timedelta(days=200)})
    pids.append((str(r.inserted_id), name, cost, sell))

CUSTOMERS = ["Rajesh Kumar", "Anita Sharma", "Vikram Traders", "Mehul Construction",
             "Sunita Devi", "Golden Hardware", "Prakash Electricals", "Neha Interiors"]
cids = []
for n in CUSTOMERS:
    r = db.customers.insert_one({"name": n, "phone": f"98{random.randint(10000000, 99999999)}",
                                 "email": n.lower().replace(" ", ".") + "@example.com",
                                 "address": "Market Road, Ahmedabad", "created_at": datetime.utcnow()})
    cids.append((str(r.inserted_id), n))

SUPPLIERS = ["Supreme Distributors", "Philips Wholesale", "Havells Agency",
             "Asian Paints Depot", "UltraTech Dealer", "Godrej Hardware Supply"]
sids = []
for n in SUPPLIERS:
    r = db.suppliers.insert_one({"name": n, "phone": f"99{random.randint(10000000, 99999999)}",
                                 "email": n.lower().replace(" ", ".") + "@example.com",
                                 "address": "Industrial Area, Ahmedabad", "created_at": datetime.utcnow()})
    sids.append((str(r.inserted_id), n))

# Sales over last 120 days (skip last two products -> dead stock)
now = datetime.utcnow()
invoice = 0
sellable = pids[:-2]
for day in range(120, 0, -1):
    date = now - timedelta(days=day, hours=random.randint(0, 10))
    for _ in range(random.randint(1, 4)):
        invoice += 1
        n_items = random.randint(1, 4)
        chosen = random.sample(sellable, n_items)
        items, total = [], 0.0
        for pid, name, cost, sell in chosen:
            qty = random.randint(1, 6)
            items.append({"product_id": pid, "name": name, "qty": qty, "price": float(sell),
                          "cost_price": float(cost), "subtotal": qty * sell})
            total += qty * sell
            db.stock_movements.insert_one({"product_id": pid, "product_name": name, "type": "out",
                                           "qty": qty, "reason": "Sale", "date": date})
        cid, cname = random.choice(cids + [(None, "Walk-in")] * 2)
        db.sales.insert_one({"invoice_no": f"INV-{invoice:05d}", "items": items, "total": total,
                             "customer_id": cid, "customer_name": cname,
                             "payment_method": random.choice(["Cash", "UPI", "UPI", "Card", "Credit"]),
                             "date": date})

# Purchases
for day in range(110, 0, -14):
    date = now - timedelta(days=day)
    sid, sname = random.choice(sids)
    chosen = random.sample(pids, random.randint(2, 5))
    items, total = [], 0.0
    for pid, name, cost, sell in chosen:
        qty = random.randint(20, 100)
        items.append({"product_id": pid, "name": name, "qty": qty, "cost": float(cost), "subtotal": qty * cost})
        total += qty * cost
        db.stock_movements.insert_one({"product_id": pid, "product_name": name, "type": "in",
                                       "qty": qty, "reason": "Purchase", "date": date})
    db.purchases.insert_one({"items": items, "total": total, "supplier_id": sid, "supplier_name": sname,
                             "status": "pending" if day < 10 else "received", "date": date})

db.settings.insert_one({"_id": "business", "name": "StockVision ERP",
                        "tagline": "Smart Inventory Forecasting & Business Intelligence Platform",
                        "email": "hello@stockvision.example", "phone": "+91 98765 43210",
                        "address": "12, Market Road, Ahmedabad, Gujarat", "gstin": "24ABCDE1234F1Z5",
                        "tax_rate": 18.0, "invoice_prefix": "INV",
                        "invoice_footer": "Thank you for your business!", "currency": "INR"})

print("Seeded:", db.products.count_documents({}), "products,",
      db.sales.count_documents({}), "sales,",
      db.purchases.count_documents({}), "purchases")
