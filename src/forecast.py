"""Demand forecasting: 3 models compared with a rolling-origin backtest.

Models
  1. snaive_wk : mean of the same weekday over the last 4 weeks (the baseline to beat)
  2. ets       : Holt-Winters exponential smoothing per product (weekly seasonality)
  3. lightgbm  : one global gradient-boosting model with lag/rolling/calendar features

Leakage control: every lag/rolling feature is shifted by >= HORIZON days, so a
28-day-ahead forecast never "sees" any demand from inside the forecast window.
Evaluation is time-based only (never a random split).
"""
import warnings
import numpy as np
import pandas as pd

from config import HORIZON, BACKTEST_FOLDS, SEED

warnings.filterwarnings("ignore")
LAGS = [28, 35, 42, 49, 364]
FEATURES = ["product_id", "category_code", "dow", "dom", "month", "doy", "weekofyear",
            "promo_flag", "holiday_flag", "lag_28", "lag_35", "lag_42", "lag_49", "lag_364",
            "sdow4", "roll_mean_7", "roll_mean_28", "roll_std_28"]


def make_features(sales: pd.DataFrame, products: pd.DataFrame, horizon: int = HORIZON) -> pd.DataFrame:
    """Append `horizon` future rows per product and build leakage-safe features."""
    sales = sales.copy()
    sales["date"] = pd.to_datetime(sales["date"])
    last = sales["date"].max()
    fut_dates = pd.date_range(last + pd.Timedelta(days=1), periods=horizon)
    fut = pd.MultiIndex.from_product([products.product_id, fut_dates], names=["product_id", "date"]).to_frame(index=False)
    fut["units_sold"] = np.nan
    fut["promo_flag"] = 0       # no planned promotions assumed; override to run what-ifs
    fut["holiday_flag"] = 0
    df = pd.concat([sales[["date", "product_id", "units_sold", "promo_flag", "holiday_flag"]], fut], ignore_index=True)
    df = df.sort_values(["product_id", "date"]).reset_index(drop=True)

    g = df.groupby("product_id")["units_sold"]
    for lag in LAGS:
        df[f"lag_{lag}"] = g.shift(lag)
    s28 = g.shift(28)
    grp = s28.groupby(df["product_id"])
    df["roll_mean_7"] = grp.transform(lambda x: x.rolling(7, min_periods=4).mean())
    df["roll_mean_28"] = grp.transform(lambda x: x.rolling(28, min_periods=14).mean())
    df["roll_std_28"] = grp.transform(lambda x: x.rolling(28, min_periods=14).std())
    df["sdow4"] = df[["lag_28", "lag_35", "lag_42", "lag_49"]].mean(axis=1)

    d = df["date"].dt
    df["dow"], df["dom"], df["month"] = d.dayofweek, d.day, d.month
    df["doy"], df["weekofyear"] = d.dayofyear, d.isocalendar().week.astype(int)
    cat_map = {c: i for i, c in enumerate(sorted(products.category.unique()))}
    df["category_code"] = df["product_id"].map(products.set_index("product_id").category.map(cat_map))
    return df


def metrics(actual, fc) -> dict:
    a, f = np.asarray(actual, float), np.asarray(fc, float)
    nz = a > 0
    return dict(
        WAPE=float(np.abs(a - f).sum() / max(a.sum(), 1e-9) * 100),
        MAPE=float((np.abs(a[nz] - f[nz]) / a[nz]).mean() * 100) if nz.any() else np.nan,
        RMSE=float(np.sqrt(((a - f) ** 2).mean())),
        Bias=float((f.sum() - a.sum()) / max(a.sum(), 1e-9) * 100),
    )


def fit_predict_lgbm(df, train_end, test_mask):
    import lightgbm as lgb
    tr = df[(df.date <= train_end) & df.units_sold.notna() & df.lag_28.notna()]
    model = lgb.LGBMRegressor(
        objective="poisson", n_estimators=400, learning_rate=0.05, num_leaves=31,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.8, min_child_samples=20,
        random_state=SEED, verbose=-1, n_jobs=2)
    model.fit(tr[FEATURES], tr["units_sold"], categorical_feature=["product_id", "category_code"])
    return np.clip(model.predict(df.loc[test_mask, FEATURES]), 0, None), model


def ets_forecast(series: pd.Series, steps: int) -> np.ndarray:
    y = series.astype(float).values[-365:]
    try:
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        fit = ExponentialSmoothing(y, trend="add", damped_trend=True, seasonal="add",
                                   seasonal_periods=7, initialization_method="estimated").fit()
        prediction = fit.forecast(steps)
        if np.isfinite(prediction).all():
            return np.clip(prediction, 0, None)
    except (ImportError, OSError, ValueError, ArithmeticError, np.linalg.LinAlgError):
        pass
    # Fixed-coefficient additive Holt-Winters when the optimized fit is unavailable.
    level, trend = y[:7].mean(), 0.0
    season = y[:7] - level
    for i in range(7, len(y)):
        j = i % 7
        prior = level
        level = .3 * (y[i] - season[j]) + .7 * (prior + .9 * trend)
        trend = .1 * (level - prior) + .9 * .9 * trend
        season[j] = .2 * (y[i] - level) + .8 * season[j]
    h = np.arange(steps)
    return np.maximum(0, level + trend * np.cumsum(.9 ** (h + 1)) + season[(len(y) + h) % 7])


def predict_all(df, origin, test_dates, products_ids):
    """Return a long frame of forecasts from all 3 models for the dates after `origin`."""
    mask = df.date.isin(test_dates)
    base = df.loc[mask, ["date", "product_id"]].copy()
    out = []
    out.append(base.assign(model="snaive_wk", forecast=df.loc[mask, "sdow4"].fillna(0).values))
    if df.attrs.get("weekly_only"):
        return out[0]
    parts = []
    for pid in products_ids:
        hist = df[(df.product_id == pid) & (df.date <= origin)].set_index("date")["units_sold"]
        fc = ets_forecast(hist, len(test_dates))
        parts.append(pd.DataFrame({"date": test_dates, "product_id": pid, "forecast": fc}))
    out.append(pd.concat(parts).assign(model="ets"))
    if df.loc[df.date.le(origin) & df.lag_28.notna(), "units_sold"].sum() == 0:
        return pd.concat(out, ignore_index=True)
    try:
        lg, _ = fit_predict_lgbm(df, origin, mask)
    except (ImportError, OSError):
        return pd.concat(out, ignore_index=True)
    out.append(base.assign(model="lightgbm", forecast=lg))
    return pd.concat(out, ignore_index=True)


def run_backtest(df, products, horizon=HORIZON, folds=BACKTEST_FOLDS):
    last_actual = df.loc[df.units_sold.notna(), "date"].max()
    res = []
    for k in range(folds):
        origin = last_actual - pd.Timedelta(days=horizon * (folds - k))
        test_dates = pd.date_range(origin + pd.Timedelta(days=1), periods=horizon)
        p = predict_all(df, origin, test_dates, products.product_id.tolist())
        p = p.merge(df[["date", "product_id", "units_sold"]], on=["date", "product_id"]).rename(columns={"units_sold": "actual"})
        p["fold"] = k
        res.append(p)
        print(f"  fold {k}: origin {origin.date()}  ->  {test_dates[0].date()}..{test_dates[-1].date()}")
    result = pd.concat(res, ignore_index=True)
    return result[result.groupby("model").fold.transform("nunique") == folds].copy()


def summarize(bt):
    overall = pd.DataFrame([{"model": m, **metrics(g.actual, g.forecast)} for m, g in bt.groupby("model")]).sort_values("WAPE")
    per_prod = pd.DataFrame([{"model": m, "product_id": p, **metrics(g.actual, g.forecast)}
                             for (m, p), g in bt.groupby(["model", "product_id"])])
    return overall, per_prod


def future_models(df, products, horizon=HORIZON):
    last_actual = df.loc[df.units_sold.notna(), "date"].max()
    fut_dates = pd.date_range(last_actual + pd.Timedelta(days=1), periods=horizon)
    return predict_all(df, last_actual, fut_dates, products.product_id.tolist())


def final_forecast(df, products, best_model, sigma, horizon=HORIZON, predictions=None):
    p = future_models(df, products, horizon) if predictions is None else predictions
    p = p[p.model == best_model].drop(columns="model").merge(sigma, on="product_id", how="left")
    p["forecast_lower"] = np.clip(p.forecast - 1.28 * p.sigma_daily, 0, None)   # ~80% band
    p["forecast_upper"] = p.forecast + 1.28 * p.sigma_daily
    return p.drop(columns="sigma_daily").round(2)
