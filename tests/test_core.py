import sys, math
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import forecast as F, inventory as I


def test_formulas():
    assert abs(I.safety_stock(1.645, 10, 9) - 1.645 * 10 * 3) < 1e-9
    assert I.reorder_point(20, 5, 12) == 112
    assert abs(I.eoq(3650, 200, 50, 0.2) - math.sqrt(2 * 3650 * 200 / 10)) < 1e-9


def test_no_future_leakage():
    """Changing demand inside the forecast window must not change that window's features."""
    rng = np.random.default_rng(0)
    dates = pd.date_range("2024-01-01", periods=500)
    sales = pd.DataFrame({"date": dates, "product_id": 1, "units_sold": rng.poisson(20, 500),
                          "promo_flag": 0, "holiday_flag": 0})
    prods = pd.DataFrame({"product_id": [1], "category": ["A"]})
    a = F.make_features(sales, prods)
    cut = dates[-30]                       # a 28-day window starts after this origin
    s2 = sales.copy(); s2.loc[s2.date > cut, "units_sold"] += 1000
    b = F.make_features(s2, prods)
    win = a.date > cut + pd.Timedelta(days=0)
    win &= a.date <= cut + pd.Timedelta(days=28)
    cols = [c for c in F.FEATURES if c.startswith(("lag_", "roll_", "sdow"))]
    pd.testing.assert_frame_equal(a.loc[win, cols], b.loc[win, cols])


def test_simulation_runs():
    out = I._simulate(np.full(30, 10.0), 3, np.full(30, 40.0), np.full(30, 50.0), 60)
    assert out["fill_rate"] > 90 and out["n_orders"] >= 1
