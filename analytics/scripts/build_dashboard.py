"""
Build the reporting tables from the CSV export, compute the same KPIs as the
DAX measures (used to cross-check the Power BI report) and render dashboard images.

    python analytics/scripts/build_dashboard.py

Outputs: analytics/images/*.png, docs/dashboard.png and analytics/data/kpi_summary.json
"""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT.parent / "docs"
DATA, IMG = ROOT / "data", ROOT / "images"

PNG_META = {"Software": None, "Title": "Invoice Analytics", "Author": "Shruti Gadilkar"}

# palette (light surface)
BLUE, GREY = "#257de0", "#a3a3a3"
TEXT, TEXT_2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT,
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT_2, "xtick.color": TEXT_2,
    "ytick.color": TEXT_2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "figure.facecolor": SURFACE,
})


def eur(x: float) -> str:
    if abs(x) >= 1e6:
        return f"€{x / 1e6:.2f}M"
    if abs(x) >= 1e5:
        return f"€{x / 1e3:.0f}K"
    if abs(x) >= 1e3:
        return f"€{x / 1e3:.1f}K"
    return f"€{x:.0f}"


def load() -> pd.DataFrame:
    """Equivalent of rpt.fact_invoice_line joined to rpt.dim_client."""
    clients = pd.read_csv(DATA / "dim_client.csv")
    header = pd.read_csv(DATA / "work_order_details.csv",
                         parse_dates=["invoice_date", "due_date", "payment_date"])
    lines = pd.read_csv(DATA / "description_details.csv")
    fact = lines.merge(header, left_on="invoiceId", right_on="work_ID", validate="many_to_one")
    fact = fact.rename(columns={"invoiceId": "invoice_ID", "Description": "service_line",
                                "TotalPrice": "net_amount", "total_amount": "gross_amount"})
    fact["days_to_pay"] = (fact["payment_date"] - fact["invoice_date"]).dt.days
    fact = fact.merge(clients[["company_ID", "company_name", "state"]], on="company_ID")
    # data-quality checks (mirror sql/03_data_quality_checks.sql)
    assert ((fact.net_amount - fact.Quantity * fact.UnitPrice).abs() < 0.01).all()
    assert ((fact.gross_amount - fact.net_amount - fact.tax_amount).abs() < 0.01).all()
    return fact


def kpis(fact: pd.DataFrame, year: int) -> dict:
    cy, py = fact[fact.invoice_date.dt.year == year], fact[fact.invoice_date.dt.year == year - 1]
    net, net_py = cy.net_amount.sum(), py.net_amount.sum()
    inv = cy.invoice_ID.nunique()
    paid = cy[cy.status == "Paid"]
    per_invoice_days = paid.drop_duplicates("invoice_ID").days_to_pay
    top5 = cy.groupby("company_name").net_amount.sum().nlargest(5).sum()
    return {
        "year": year,
        "net_revenue": round(net, 2),
        "revenue_py": round(net_py, 2),
        "revenue_yoy_pct": round((net - net_py) / net_py * 100, 1),
        "vat_collected": round(cy.tax_amount.sum(), 2),
        "invoice_count": int(inv),
        "active_clients": int(cy.company_ID.nunique()),
        "avg_invoice_value": round(net / inv, 2),
        "collection_rate_pct": round(paid.gross_amount.sum() / cy.gross_amount.sum() * 100, 1),
        "outstanding_amount": round(cy[cy.status != "Paid"].gross_amount.sum(), 2),
        "avg_days_to_pay": round(per_invoice_days.mean(), 1),
        "top5_client_share_pct": round(top5 / net * 100, 1),
    }


def style_ax(ax, title: str, subtitle: str = "") -> None:
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", pad=18 if subtitle else 8)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9, color=TEXT_2)
    ax.tick_params(length=0)


def chart_monthly(ax, fact, year):
    m = fact.groupby([fact.invoice_date.dt.year, fact.invoice_date.dt.month]).net_amount.sum()
    months = range(1, 13)
    labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    for y, col, z in ((year - 1, GREY, 2), (year, BLUE, 3)):
        vals = [m.get((y, k), 0) for k in months]
        ax.plot(list(months), vals, color=col, lw=2, marker="o", ms=4, zorder=z)
        ax.text(12.25, vals[-1], str(y), color=TEXT, va="center", fontsize=9, fontweight="bold")
    ax.set_xticks(list(months), labels)
    ax.set_xlim(0.6, 12.9)
    ax.yaxis.set_major_formatter(lambda v, _: eur(v))
    ax.grid(axis="x", visible=False)
    style_ax(ax, "Net revenue by month", f"Net revenue in EUR, {year} compared with {year - 1}")


def chart_ytd(ax, fact, year):
    for y, col, z in ((year - 1, GREY, 2), (year, BLUE, 3)):
        d = fact[fact.invoice_date.dt.year == y]
        s = d.groupby(d.invoice_date.dt.dayofyear).net_amount.sum().cumsum()
        ax.plot(s.index, s.values, color=col, lw=2, zorder=z)
        ax.text(s.index[-1] + 4, s.values[-1], f"{y}  {eur(s.values[-1])}",
                color=TEXT, va="center", fontsize=9, fontweight="bold")
    ax.set_xlim(0, 420)
    ax.set_xticks([1, 91, 182, 274, 365], ["Jan", "Apr", "Jul", "Oct", "Dec"])
    ax.yaxis.set_major_formatter(lambda v, _: eur(v))
    ax.grid(axis="x", visible=False)
    style_ax(ax, "Year-to-date revenue", "Cumulative net revenue from 1 January")


def chart_clients(ax, fact, year):
    d = fact[fact.invoice_date.dt.year == year]
    s = d.groupby("company_name").net_amount.sum().nlargest(8).sort_values()
    names = [n.replace(" GmbH", "") for n in s.index]
    ax.barh(names, s.values, color=BLUE, height=0.6)
    for i, v in enumerate(s.values):
        ax.text(v + s.max() * 0.01, i, eur(v), va="center", fontsize=9, color=TEXT)
    ax.set_xlim(0, s.max() * 1.18)
    ax.xaxis.set_major_formatter(lambda v, _: eur(v))
    ax.grid(axis="y", visible=False)
    style_ax(ax, f"Top 8 clients, {year}", "Net revenue in EUR")


def chart_services(ax, fact, year):
    d = fact[fact.invoice_date.dt.year == year]
    s = (d.groupby("service_line").net_amount.sum() / d.net_amount.sum() * 100).sort_values()
    ax.barh(s.index, s.values, color=BLUE, height=0.6)
    for i, v in enumerate(s.values):
        ax.text(v + 0.6, i, f"{v:.1f}%", va="center", fontsize=9, color=TEXT)
    ax.set_xlim(0, s.max() * 1.18)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="y", visible=False)
    style_ax(ax, f"Service mix, {year}", "Share of net revenue by service line")


def tiles(fig, k, rect):
    items = [
        ("Net Revenue", eur(k["net_revenue"]), f"{k['revenue_yoy_pct']:+.1f}% vs. {k['year'] - 1}"),
        ("Invoices", f"{k['invoice_count']}", f"{k['active_clients']} active clients"),
        ("Avg Invoice Value", eur(k["avg_invoice_value"]), "net, excl. VAT"),
        ("Collection Rate", f"{k['collection_rate_pct']:.1f}%", f"{eur(k['outstanding_amount'])} outstanding"),
        ("Avg Days to Pay", f"{k['avg_days_to_pay']:.0f} days", "paid invoices only"),
        ("Top 5 Client Share", f"{k['top5_client_share_pct']:.1f}%", "of Net Revenue"),
    ]
    x0, y0, w, h = rect
    gap = 0.012
    tw = (w - gap * (len(items) - 1)) / len(items)
    for i, (label, value, note) in enumerate(items):
        ax = fig.add_axes([x0 + i * (tw + gap), y0, tw, h])
        ax.set_facecolor("#f6f7f9")
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
        ax.text(0.08, 0.76, label, fontsize=9.5, color=TEXT_2, transform=ax.transAxes)
        ax.text(0.08, 0.40, value, fontsize=19, fontweight="bold", color=TEXT, transform=ax.transAxes)
        ax.text(0.08, 0.14, note, fontsize=8.5, color=TEXT_2, transform=ax.transAxes)


def main() -> None:
    IMG.mkdir(exist_ok=True)
    fact = load()
    year = int(fact.invoice_date.dt.year.max())
    k = kpis(fact, year)
    (DATA / "kpi_summary.json").write_text(json.dumps(k, indent=2))

    # full dashboard page
    fig = plt.figure(figsize=(16, 10.2), dpi=110)
    fig.text(0.04, 0.955, "Invoice Analytics Dashboard", fontsize=20, fontweight="bold")
    fig.text(0.04, 0.925, f"Calendar year {year}  ·  sample data",
             fontsize=10.5, color=TEXT_2)
    tiles(fig, k, (0.04, 0.78, 0.92, 0.11))
    chart_monthly(fig.add_axes([0.06, 0.42, 0.40, 0.29]), fact, year)
    chart_ytd(fig.add_axes([0.55, 0.42, 0.40, 0.29]), fact, year)
    chart_clients(fig.add_axes([0.15, 0.06, 0.31, 0.27]), fact, year)
    chart_services(fig.add_axes([0.66, 0.06, 0.29, 0.27]), fact, year)
    fig.savefig(IMG / "dashboard.png", dpi=110, metadata=PNG_META)
    DOCS.mkdir(exist_ok=True)
    fig.savefig(DOCS / "dashboard.png", dpi=110, metadata=PNG_META)
    plt.close(fig)

    # single charts for the README
    for name, fn in (("monthly_revenue", chart_monthly), ("revenue_ytd", chart_ytd),
                     ("top_clients", chart_clients), ("service_mix", chart_services)):
        fig, ax = plt.subplots(figsize=(8, 4.2), dpi=120)
        fn(ax, fact, year)
        fig.tight_layout()
        fig.savefig(IMG / f"{name}.png", metadata=PNG_META)
        plt.close(fig)
    print(json.dumps(k, indent=2))


if __name__ == "__main__":
    main()
