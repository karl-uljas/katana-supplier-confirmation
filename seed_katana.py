#!/usr/bin/env python3
"""Fill a Katana (trial) account with the fictional Pinewick Furniture demo data.

Creates 4 suppliers, 7 materials and 4 purchase orders (PO-1001 ... PO-1004) that match
the sample confirmation PDFs. Safe to run twice: anything that already exists is skipped.

Usage:
    export KATANA_API_KEY="your-key"        # Windows PowerShell:  $env:KATANA_API_KEY="your-key"
    python3 seed_katana.py                  # create the data
    python3 seed_katana.py --dry-run        # only show what would be created
    python3 seed_katana.py --reset          # put PO-1001..1004 back to their original state
                                            # (quantities, prices, dates, notes)
    python3 seed_katana.py --reset PO-1002  # reset only the orders you list
No extra packages needed (standard library only).
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date

from demo_data import MATERIALS, PURCHASE_ORDERS, SUPPLIERS

BASE = os.environ.get("KATANA_BASE_URL", "https://api.katanamrp.com/v1")
KEY = os.environ.get("KATANA_API_KEY", "").strip()
DRY = "--dry-run" in sys.argv


def api(method, path, body=None, query=None):
    """Call the Katana API, about 1 request per second (limit is 60/min), retrying on 429."""
    url = BASE + path + ("?" + urllib.parse.urlencode(query, doseq=True) if query else "")
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(5):
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(1.05)
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "5"))
                print(f"  rate limited, waiting {wait}s")
                time.sleep(wait)
                continue
            detail = e.read().decode(errors="replace")
            sys.exit(f"\nKatana API error {e.code} on {method} {path}:\n{detail}")
    sys.exit("Gave up after repeated rate limiting.")


def iso(d):
    return f"{d}T00:00:00.000Z"


def main():
    if not KEY:
        sys.exit("Set KATANA_API_KEY first (Katana: Settings > API > Add new API key).")

    # 1. Location: use the primary location (or the first one that allows purchases)
    locations = api("GET", "/locations")["data"]
    loc = next((l for l in locations if l.get("is_primary")), None) or \
          next((l for l in locations if l.get("purchase_allowed")), None) or locations[0]
    print(f"Location: {loc['name']} (id {loc['id']})")

    if "--reset" in sys.argv:
        price = {m["sku"]: m["price"] for m in MATERIALS}
        only = [a.upper() for a in sys.argv[1:] if a.upper().startswith("PO-")]
        for po in PURCHASE_ORDERS:
            if only and po["order_no"] not in only:
                continue
            found = api("GET", "/purchase_orders", query={"order_no": po["order_no"]})["data"]
            if not found:
                print(f"{po['order_no']} not found, run without --reset first")
                continue
            order = found[0]
            wanted = dict(po["rows"])
            for row in order.get("purchase_order_rows", []):
                sku = api("GET", f"/variants/{row['variant_id']}").get("sku")
                if sku in wanted and (row["quantity"] != wanted[sku] or row["price_per_unit"] != price[sku]):
                    api("PATCH", f"/purchase_order_rows/{row['id']}",
                        {"quantity": wanted[sku], "price_per_unit": price[sku]})
            api("PATCH", f"/purchase_orders/{order['id']}",
                {"expected_arrival_date": iso(po["expected"]), "additional_info": ""})
            print(f"Reset {po['order_no']}")
        return

    # 2. Suppliers
    supplier_ids = {}
    existing = {s["name"]: s["id"] for s in api("GET", "/suppliers", query={"limit": 100})["data"]}
    for s in SUPPLIERS:
        if s["name"] in existing:
            supplier_ids[s["key"]] = existing[s["name"]]
            print(f"Supplier exists: {s['name']}")
        elif DRY:
            print(f"[dry-run] would create supplier {s['name']}")
        else:
            r = api("POST", "/suppliers", {"name": s["name"], "email": s["email"], "currency": "EUR"})
            supplier_ids[s["key"]] = r["id"]
            print(f"Created supplier {s['name']} (id {r['id']})")

    # 3. Materials (each with one variant carrying our SKU)
    variant_ids = {}
    for m in MATERIALS:
        found = api("GET", "/variants", query={"sku": m["sku"]})["data"]
        found = [v for v in found if v.get("sku") == m["sku"]]
        if found:
            variant_ids[m["sku"]] = found[0]["id"]
            print(f"Material exists: {m['sku']}")
            continue
        if DRY:
            print(f"[dry-run] would create material {m['sku']} {m['name']}")
            continue
        r = api("POST", "/materials", {
            "name": m["name"], "uom": m["uom"],
            "default_supplier_id": supplier_ids.get(m["supplier"]),
            "variants": [{"sku": m["sku"], "purchase_price": m["price"],
                          "supplier_item_codes": [m["supplier_code"]]}]})
        variant_ids[m["sku"]] = r["variants"][0]["id"]
        print(f"Created material {m['sku']} (variant id {variant_ids[m['sku']]})")

    # 4. Purchase orders
    price = {m["sku"]: m["price"] for m in MATERIALS}
    for po in PURCHASE_ORDERS:
        if api("GET", "/purchase_orders", query={"order_no": po["order_no"]})["data"]:
            print(f"Purchase order exists: {po['order_no']}")
            continue
        if DRY:
            print(f"[dry-run] would create {po['order_no']}")
            continue
        r = api("POST", "/purchase_orders", {
            "order_no": po["order_no"], "entity_type": "regular", "status": "NOT_RECEIVED",
            "supplier_id": supplier_ids[po["supplier"]], "currency": "EUR", "location_id": loc["id"],
            "order_created_date": iso(date.today().isoformat()), "expected_arrival_date": iso(po["expected"]),
            "purchase_order_rows": [{"variant_id": variant_ids[sku], "quantity": qty, "price_per_unit": price[sku]}
                                    for sku, qty in po["rows"]]})
        print(f"Created {po['order_no']} (id {r['id']})")

    print("\nDone. Open Katana > Buy to see the purchase orders.")


if __name__ == "__main__":
    main()
