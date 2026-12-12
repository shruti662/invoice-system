"""
Generate a reproducible synthetic dataset that follows the invoice_system schema.

The data is fictional and only used to demonstrate the reporting layer
(SQL views, DAX measures and dashboard). Run:

    python analytics/scripts/generate_sample_data.py
"""
from pathlib import Path
import random
from datetime import date, timedelta

import pandas as pd

SEED = 42
OUT = Path(__file__).resolve().parents[1] / "data"
START, END = date(2024, 1, 1), date(2025, 12, 31)

CITIES = [
    ("Köln", "Nordrhein-Westfalen"), ("Düsseldorf", "Nordrhein-Westfalen"),
    ("Dortmund", "Nordrhein-Westfalen"), ("Siegen", "Nordrhein-Westfalen"),
    ("Frankfurt am Main", "Hessen"), ("München", "Bayern"), ("Stuttgart", "Baden-Württemberg"),
    ("Hamburg", "Hamburg"), ("Berlin", "Berlin"),
]
PREFIX = ["Apex", "Nova", "Sigma", "Vertex", "Orion", "Zenith", "Helix", "Quanta",
          "Lumen", "Stratus", "Cobalt", "Kestrel", "Meridian", "Pinnacle", "Atlas",
          "Vega", "Nimbus", "Solace", "Trident", "Aurora", "Falcon", "Crest"]
SUFFIX = ["Logistics", "Pharma", "Textiles", "Infra", "Foods", "Auto Parts",
          "Engineering", "Retail", "Energy", "Chemicals"]

# service line -> (unit price range in EUR, VAT %)
SERVICES = {
    "Software Development": ((2_500, 11_000), 19),
    "Maintenance & Support": ((500, 2_200), 19),
    "Cloud Hosting": ((300, 1_500), 19),
    "Consulting": ((900, 3_600), 19),
    "Hardware Supply": ((150, 900), 19),
    "Training": ((600, 1_800), 19),
}


def main() -> None:
    rng = random.Random(SEED)
    OUT.mkdir(parents=True, exist_ok=True)

    # --- dim_client (company_details + company_address) ---------------------
    names = rng.sample([f"{p} {s}" for p in PREFIX for s in SUFFIX], 24)
    clients = []
    for cid, name in enumerate(names, start=1):
        city, state = rng.choice(CITIES)
        clients.append({
            "company_ID": cid,
            "company_name": f"{name} GmbH",
            "city": city,
            "state": state,
            "country": "Germany",
            "segment": rng.choices(["Enterprise", "SME"], weights=[1, 2])[0],
            "created_date": (START - timedelta(days=rng.randint(30, 900))).isoformat(),
        })
    weight = {c["company_ID"]: (3.0 if c["segment"] == "Enterprise" else 1.0) * rng.uniform(0.5, 1.5)
              for c in clients}

    # --- work_order_details (invoice header) + description_details (lines) --
    invoices, lines = [], []
    inv_id, line_id = 1000, 1
    day = START
    while day <= END:
        if day.weekday() < 5:
            # mild growth in 2025 plus a year-end peak
            base = 1.3 if day.year == 2025 else 1.2
            base *= 1.35 if day.month in (3, 12) else 1.0
            for _ in range(rng.choices([0, 1, 2, 3], weights=[4, 4, 2, 1])[0] if rng.random() < base / 1.6 else 0):
                cid = rng.choices(list(weight), weights=list(weight.values()))[0]
                due = day + timedelta(days=30)
                if day >= END - timedelta(days=45) and rng.random() < 0.7:
                    paid, status = None, "Open"
                elif rng.random() < 0.06:
                    paid, status = None, "Overdue"
                else:
                    paid = day + timedelta(days=max(3, int(rng.gauss(32, 12))))
                    status = "Paid"
                invoices.append({
                    "work_ID": inv_id,
                    "invoice_no": f"INV-{day.year}-{inv_id:05d}",
                    "company_ID": cid,
                    "invoice_date": day.isoformat(),
                    "due_date": due.isoformat(),
                    "payment_date": paid.isoformat() if paid else "",
                    "status": status,
                })
                for _ in range(rng.randint(1, 4)):
                    svc = rng.choice(list(SERVICES))
                    (lo, hi), vat = SERVICES[svc]
                    qty = rng.randint(1, 5)
                    unit = round(rng.uniform(lo, hi), -1)
                    net = qty * unit
                    lines.append({
                        "description_ID": line_id,
                        "invoiceId": inv_id,
                        "Description": svc,
                        "Quantity": qty,
                        "UnitPrice": unit,
                        "TotalPrice": net,
                        "percentage_value": vat,
                        "tax_amount": round(net * vat / 100, 2),
                        "total_amount": round(net * (1 + vat / 100), 2),
                    })
                    line_id += 1
                inv_id += 1
        day += timedelta(days=1)

    pd.DataFrame(clients).to_csv(OUT / "dim_client.csv", index=False)
    pd.DataFrame(invoices).to_csv(OUT / "work_order_details.csv", index=False)
    pd.DataFrame(lines).to_csv(OUT / "description_details.csv", index=False)
    print(f"{len(clients)} clients, {len(invoices)} invoices, {len(lines)} invoice lines -> {OUT}")


if __name__ == "__main__":
    main()
