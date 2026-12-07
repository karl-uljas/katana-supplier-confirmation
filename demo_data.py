"""Shared fictional demo data: one source of truth for the PDFs and the Katana seed script."""

COMPANY = {
    "name": "Pinewick Furniture OÜ",
    "address": ["Kalda tee 14", "11415 Tallinn", "Estonia"],
}

SUPPLIERS = [
    {"key": "lumivald", "name": "Lumivald Timber OÜ", "email": "sales@lumivald.example",
     "address": ["Metsa 8", "50104 Tartu", "Estonia"], "lang": "en"},
    {"key": "kesselbach", "name": "Kesselbach Beschläge GmbH", "email": "vertrieb@kesselbach.example",
     "address": ["Industriestraße 21", "33602 Bielefeld", "Germany"], "lang": "de"},
    {"key": "vilnora", "name": "Vilnora Textiles UAB", "email": "orders@vilnora.example",
     "address": ["Audėjų g. 5", "LT-01101 Vilnius", "Lithuania"], "lang": "en"},
    {"key": "saarepind", "name": "Saarepind Coatings OÜ", "email": "info@saarepind.example",
     "address": ["Sadama 3", "93815 Kuressaare", "Estonia"], "lang": "en"},
]

# sku, name, uom, purchase price, supplier key, supplier's own item code
MATERIALS = [
    {"sku": "MAT-OAK-2000", "name": "Oak board 2000x200x25 mm", "uom": "pcs", "price": 18.40, "supplier": "lumivald", "supplier_code": "LT-OB-2025"},
    {"sku": "MAT-PLY-18", "name": "Birch plywood 18 mm 1250x2500", "uom": "pcs", "price": 42.00, "supplier": "lumivald", "supplier_code": "LT-BP-18"},
    {"sku": "MAT-HINGE-35", "name": "Concealed hinge 35 mm", "uom": "pcs", "price": 1.85, "supplier": "kesselbach", "supplier_code": "KB-35-110", "name_de": "Topfscharnier 35 mm, 110°"},
    {"sku": "MAT-SLIDE-450", "name": "Drawer slide 450 mm", "uom": "pcs", "price": 6.20, "supplier": "kesselbach", "supplier_code": "KB-AUSZ-450", "name_de": "Vollauszug 450 mm"},
    {"sku": "MAT-FABRIC-GRY", "name": "Upholstery fabric, grey", "uom": "m", "price": 14.50, "supplier": "vilnora", "supplier_code": "VT-UPH-GR"},
    {"sku": "MAT-FOAM-40", "name": "Seat foam 40 mm", "uom": "pcs", "price": 9.80, "supplier": "vilnora", "supplier_code": "VT-FM-40"},
    {"sku": "MAT-OIL-1L", "name": "Hardwax oil 1 L", "uom": "pcs", "price": 21.00, "supplier": "saarepind", "supplier_code": "SP-HWO-1"},
]

# Purchase orders as Pinewick placed them in Katana (expected arrival = what Pinewick asked for)
PURCHASE_ORDERS = [
    {"order_no": "PO-1001", "supplier": "lumivald", "expected": "2026-12-01",
     "rows": [("MAT-OAK-2000", 120), ("MAT-PLY-18", 40)]},
    {"order_no": "PO-1002", "supplier": "kesselbach", "expected": "2026-12-01",
     "rows": [("MAT-HINGE-35", 500), ("MAT-SLIDE-450", 200)]},
    {"order_no": "PO-1003", "supplier": "vilnora", "expected": "2026-12-03",
     "rows": [("MAT-FABRIC-GRY", 300), ("MAT-FOAM-40", 150)]},
    {"order_no": "PO-1004", "supplier": "saarepind", "expected": "2026-12-02",
     "rows": [("MAT-OIL-1L", 60)]},
]

# What each supplier confirms back. Overrides vs the PO: price / quantity / delivery date.
CONFIRMATIONS = [
    {"file": "01_Lumivald_confirmation_PO-1001_all_match.pdf", "order_no": "PO-1001", "conf_no": "LT-OC-58213",
     "date": "2026-11-21", "delivery": "2026-12-08", "overrides": {}},
    {"file": "02_Kesselbach_Auftragsbestaetigung_PO-1002_all_match_DE.pdf", "order_no": "PO-1002", "conf_no": "AB-2026-4471",
     "date": "2026-11-21", "delivery": "2026-12-07", "overrides": {}},
    {"file": "03_Vilnora_confirmation_PO-1003_price_change.pdf", "order_no": "PO-1003", "conf_no": "VT-2611-093",
     "date": "2026-11-22", "delivery": "2026-12-10", "overrides": {"MAT-FABRIC-GRY": {"price": 15.20}}},
    {"file": "04_Saarepind_confirmation_PO-1004_short_quantity.pdf", "order_no": "PO-1004", "conf_no": "SP-0417",
     "date": "2026-11-22", "delivery": "2026-12-04", "overrides": {"MAT-OIL-1L": {"qty": 45}},
     "note": "Due to raw material shortage we can deliver 45 pcs now. The remaining 15 pcs will follow in January."},
]

def material(sku):
    return next(m for m in MATERIALS if m["sku"] == sku)

def supplier(key):
    return next(s for s in SUPPLIERS if s["key"] == key)
