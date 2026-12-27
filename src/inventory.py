"""Inventory logic: safety stock, reorder point, EOQ, status flags, and a
day-by-day simulation that compares a rule-of-thumb policy with the
forecast-driven policy using *actual* out-of-sample demand."""
import math
import numpy as np
import pandas as pd
from scipy.stats import norm
from config import SERVICE_LEVELS, DEFAULT_SERVICE_LEVEL, SEED


# ----------------------------------------------------------- core formulas
def safety_stock(z, sigma_daily, lead_time):      # Z * sigma_d * sqrt(L)
    return z * sigma_daily * math.sqrt(lead_time)

def reorder_point(d, lead_time, ss):              # d*L + SS
    return d * lead_time + ss

def eoq(annual_demand, order_cost, unit_cost, holding_rate):   # sqrt(2DS/H)
    h = unit_cost * holding_rate
    return math.sqrt(2 * annual_demand * order_cost / h) if annual_demand > 0 else 1.0


# ----------------------------------------------------------- stock snapshot
def make_snapshot(sales, products, path):
    """Simulated 'current stock' so the dashboard has something to flag.
    Replace data/inventory_snapshot.csv with real on-hand numbers when you have them."""
    if path.exists():
        return pd.read_csv(path)
    rng = np.random.default_rng(SEED + 1)
    recent = sales.sort_values("date").groupby("product_id").tail(28).groupby("product_id").units_sold.mean()
    snap = pd.DataFrame({"product_id": recent.index})
    cover = rng.choice([3, 8, 15, 25, 40, 70], size=len(snap))
    snap["on_hand"] = np.round(recent.values * cover).astype(int)
    snap["on_order"] = np.where(rng.random(len(snap)) < 0.3, np.round(recent.values * 14).astype(int), 0)
    snap.to_csv(path, index=False)
    return snap


# ----------------------------------------------------------- recommendations
def build_recommendations(forecast, sigma, products, snapshot, service_level=DEFAULT_SERVICE_LEVEL):
    z = norm.ppf(service_level)
    d = forecast.groupby("product_id").forecast.mean().rename("avg_daily_forecast")
    r = products.merge(d, on="product_id").merge(sigma, on="product_id").merge(snapshot, on="product_id")
    r["service_level"] = service_level
    r["safety_stock"] = [safety_stock(z, s, L) for s, L in zip(r.sigma_daily, r.lead_time_days)]
    r["reorder_point"] = [reorder_point(a, L, ss) for a, L, ss in zip(r.avg_daily_forecast, r.lead_time_days, r.safety_stock)]
    r["eoq"] = [eoq(a * 365, S, c, h) for a, S, c, h in zip(r.avg_daily_forecast, r.order_cost, r.unit_cost, r.holding_rate)]
    r["inventory_position"] = r.on_hand + r.on_order
    r["days_of_cover"] = r.on_hand / r.avg_daily_forecast.clip(lower=1e-6)
    lt_mean = r.avg_daily_forecast * r.lead_time_days
    lt_sd = (r.sigma_daily * np.sqrt(r.lead_time_days)).clip(lower=1e-6)
    r["stockout_prob_lead_time"] = 1 - norm.cdf((r.on_hand + r.on_order - lt_mean) / lt_sd)
    r["status"] = np.select(
        [r.inventory_position <= r.reorder_point, r.inventory_position > r.reorder_point + 1.5 * r.eoq],
        ["Reorder now", "Overstock"], default="Healthy")
    k = np.maximum(1, np.ceil((r.reorder_point - r.inventory_position + 1) / r.eoq.clip(lower=1)))
    r["suggested_order_qty"] = np.where(r.status == "Reorder now", np.ceil(k * r.eoq), 0)
    r["excess_value"] = np.where(r.status == "Overstock",
                                 (r.inventory_position - r.reorder_point - r.eoq) * r.unit_cost, 0.0)
    cols = ["product_id", "product_name", "category", "service_level", "avg_daily_forecast", "sigma_daily",
            "lead_time_days", "safety_stock", "reorder_point", "eoq", "on_hand", "on_order", "inventory_position",
            "days_of_cover", "stockout_prob_lead_time", "status", "suggested_order_qty", "excess_value"]
    return r[cols].round(2)


# ----------------------------------------------------------- simulation
def _simulate(demand, L, rop, q, init_on_hand):
    """(s,Q) policy, lost sales, deterministic lead time. rop/q are per-day arrays."""
    n = len(demand)
    on_hand, arrivals = float(init_on_hand), np.zeros(n + L + 1)
    pipeline = 0.0
    inv_sum = lost = sold = 0.0
    orders = stockout_days = 0
    for t in range(n):
        on_hand += arrivals[t]; pipeline -= arrivals[t]
        dem = demand[t]
        s = min(on_hand, dem); on_hand -= s; sold += s
        if dem > s: lost += dem - s; stockout_days += 1
        inv_sum += on_hand
        ip = on_hand + pipeline
        if ip <= rop[t] and q[t] > 0:
            k = max(1, math.ceil((rop[t] - ip + 1) / q[t]))
            qty = k * q[t]; arrivals[t + L] += qty; pipeline += qty; orders += 1
    return dict(units_sold=sold, units_lost=lost, fill_rate=sold / max(sold + lost, 1e-9) * 100,
                stockout_days=stockout_days, avg_inventory=inv_sum / n, n_orders=orders)


def run_simulation(bt, best_model, products, sales, sim_folds, service_levels=SERVICE_LEVELS, horizon=28):
    """Fold 0 of the backtest is calibration only (gives sigma for fold 1); folds 1..N are simulated."""
    b = bt[bt.model == best_model].copy()
    b["err"] = b.actual - b.forecast
    sales = sales.assign(date=pd.to_datetime(sales.date))
    rows = []
    folds = sorted(b.fold.unique())[-sim_folds:]
    for _, p in products.iterrows():
        pb = b[b.product_id == p.product_id].sort_values("date")
        demand = pb[pb.fold.isin(folds)].actual.values
        n = len(demand)
        first_day = pb[pb.fold == folds[0]].date.min()
        hist = sales[(sales.product_id == p.product_id) & (sales.date < first_day)].sort_values("date")
        d0 = hist.units_sold.tail(28).mean()
        init = d0 * (p.lead_time_days + 7)
        def sched(fn):
            return np.concatenate([fn(f, i) for i, f in enumerate(folds)])
        # per-fold parameters (no peeking: sigma from the previous fold, baseline MA from before the fold)
        def ma_prev(f, i):
            start = pb[pb.fold == f].date.min()
            h = sales[(sales.product_id == p.product_id) & (sales.date < start)].sort_values("date")
            return h.units_sold.tail(28).mean()
        base_rop = sched(lambda f, i: np.full(horizon, ma_prev(f, i) * (p.lead_time_days + 3)))
        base_q = sched(lambda f, i: np.full(horizon, max(1.0, ma_prev(f, i) * 14)))
        res = {"baseline": _simulate(demand, p.lead_time_days, base_rop, base_q, init)}
        for sl in service_levels:
            z = norm.ppf(sl)
            def rop_fn(f, i, z=z):
                fc = pb[pb.fold == f].forecast.mean()
                sg = pb_prev_sigma(pb, f)
                return np.full(horizon, fc * p.lead_time_days + z * sg * math.sqrt(p.lead_time_days))
            def q_fn(f, i):
                fc = pb[pb.fold == f].forecast.mean()
                return np.full(horizon, max(1.0, eoq(fc * 365, p.order_cost, p.unit_cost, p.holding_rate)))
            res[f"optimized_{sl:.3f}"] = _simulate(demand, p.lead_time_days, sched(rop_fn), sched(q_fn), init)
        margin = p.unit_price - p.unit_cost
        for pol, m in res.items():
            hold = m["avg_inventory"] * p.unit_cost * p.holding_rate / 365 * n
            order = m["n_orders"] * p.order_cost
            lostc = m["units_lost"] * margin
            rows.append(dict(product_id=p.product_id, product_name=p.product_name, category=p.category,
                             policy=pol, sim_days=n, **{k: round(v, 2) for k, v in m.items()},
                             holding_cost=round(hold, 2), ordering_cost=round(order, 2),
                             stockout_cost=round(lostc, 2), total_cost=round(hold + order + lostc, 2)))
    return pd.DataFrame(rows)


def pb_prev_sigma(pb, fold):
    prev = pb[pb.fold == fold - 1]
    return float((prev.actual - prev.forecast).std()) if len(prev) else float((pb.actual - pb.forecast).std())


def tradeoff_table(sim):
    g = sim.groupby("policy").agg(
        fill_rate=("fill_rate", "mean"), stockout_days=("stockout_days", "sum"),
        avg_inventory_units=("avg_inventory", "sum"), holding_cost=("holding_cost", "sum"),
        ordering_cost=("ordering_cost", "sum"), stockout_cost=("stockout_cost", "sum"),
        total_cost=("total_cost", "sum")).reset_index()
    g["service_level"] = g.policy.map(lambda s: np.nan if s == "baseline" else float(s.split("_")[1]))
    return g.round(2).assign(service_level=g["service_level"])
