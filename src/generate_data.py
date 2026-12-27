"""Create a realistic synthetic retail dataset (3 years, daily, 30 SKUs).

Why synthetic? It lets the project run anywhere with zero downloads, and the
generating process is known, so you can verify the models recover it.
Swap in a real shop's sales by writing a CSV with the same columns:
    sales_daily.csv : date, product_id, units_sold, price, promo_flag, holiday_flag
    products.csv    : product_id, product_name, category, unit_cost, unit_price,
                      lead_time_days, order_cost, holding_rate
"""
import numpy as np
import pandas as pd
from config import DATA_DIR, SEED

START, END = "2023-01-01", "2025-12-31"

# Approximate Indian festival dates (demand uplift in the 7 days before)
FESTIVALS = pd.to_datetime([
    "2023-03-08", "2023-08-30", "2023-11-12",
    "2024-03-25", "2024-08-19", "2024-11-01",
    "2025-03-14", "2025-08-09", "2025-10-20",
])

CATEGORIES = {
    "Staples":   ["Basmati Rice 5kg", "Atta 10kg", "Toor Dal 1kg", "Sugar 5kg", "Cooking Oil 1L", "Salt 1kg", "Tea 500g"],
    "Snacks":    ["Namkeen Mix", "Biscuits Family Pack", "Potato Chips", "Chocolate Bar", "Instant Noodles", "Cold Drink 2L", "Peanut Butter"],
    "Personal":  ["Shampoo 340ml", "Soap 4-pack", "Toothpaste 150g", "Face Wash", "Hand Wash 500ml", "Hair Oil 200ml", "Deodorant"],
    "Household": ["Detergent 2kg", "Dish Wash 750ml", "Floor Cleaner 1L", "Tissue Roll 6-pack", "Garbage Bags", "Mosquito Coil", "Air Freshener"],
    "Seasonal":  ["Sunscreen SPF50", "Cough Syrup", "Dry Fruits 500g", "Festive Sweets Box"],
}
SEASON_PEAK = {  # day-of-year of annual peak, strength
    "Staples": (0, 0.05), "Snacks": (150, 0.15), "Personal": (120, 0.10),
    "Household": (0, 0.05), "Seasonal": (None, 0.0),
}


def build_products(rng):
    rows, pid = [], 1
    for cat, names in CATEGORIES.items():
        for name in names:
            cost = float(np.round(rng.uniform(20, 400), 2))
            rows.append(dict(
                product_id=pid, product_name=name, category=cat,
                unit_cost=cost, unit_price=float(np.round(cost * rng.uniform(1.15, 1.6), 2)),
                lead_time_days=int(rng.choice([3, 5, 7, 10, 14])),
                order_cost=float(rng.choice([150, 250, 400, 600])),
                holding_rate=float(rng.choice([0.18, 0.22, 0.25])),  # annual, fraction of unit cost
                base_demand=float(rng.uniform(6, 60)),
            ))
            pid += 1
    return pd.DataFrame(rows)


def build_sales(products, rng):
    dates = pd.date_range(START, END, freq="D")
    dow_mult = np.array([0.90, 0.88, 0.90, 0.95, 1.05, 1.25, 1.20])  # Mon..Sun
    hol = np.zeros(len(dates))
    for f in FESTIVALS:
        gap = (f - dates).days
        hol += np.where((gap >= 0) & (gap <= 7), 1, 0)
    hol = (hol > 0).astype(int)
    doy = dates.dayofyear.values
    t = np.arange(len(dates)) / len(dates)

    frames = []
    for _, p in products.iterrows():
        trend = 1 + rng.uniform(-0.10, 0.30) * t
        peak, amp = SEASON_PEAK[p.category]
        if p.category == "Seasonal":
            amp, peak = 0.5, int(rng.choice([100, 330]))
        season = 1 + amp * np.cos(2 * np.pi * (doy - (peak or 0)) / 365.25)
        # promotions: 7-10 day windows, ~6 per year
        promo = np.zeros(len(dates), dtype=int)
        for _ in range(18):
            s = int(rng.integers(0, len(dates) - 10))
            promo[s:s + int(rng.integers(5, 10))] = 1
        hol_effect = 1 + hol * (0.9 if p.category in ("Seasonal", "Snacks") else 0.35)
        mean = p.base_demand * trend * season * dow_mult[dates.dayofweek] * (1 + 0.45 * promo) * hol_effect
        # negative binomial -> over-dispersed counts like real retail
        r = 12.0
        units = rng.negative_binomial(r, r / (r + mean))
        price = np.round(p.unit_price * (1 - 0.12 * promo), 2)
        frames.append(pd.DataFrame(dict(
            date=dates, product_id=p.product_id, units_sold=units,
            price=price, promo_flag=promo, holiday_flag=hol)))
    return pd.concat(frames, ignore_index=True)


def main():
    rng = np.random.default_rng(SEED)
    products = build_products(rng)
    sales = build_sales(products, rng)
    products.drop(columns="base_demand").to_csv(DATA_DIR / "products.csv", index=False)
    sales.to_csv(DATA_DIR / "sales_daily.csv", index=False)
    print(f"products: {len(products)}  sales rows: {len(sales):,}  "
          f"{sales.date.min().date()} -> {sales.date.max().date()}")


if __name__ == "__main__":
    main()
