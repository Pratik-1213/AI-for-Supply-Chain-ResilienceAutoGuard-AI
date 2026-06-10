"""
ForecastIQ — ML-driven demand & disruption forecasting.

For any part we forecast the next N days of demand and lead-time using
Exponential Smoothing (Holt-Winters) with weekly seasonality, and we derive a
*disruption probability* from the forecasted lead-time trend plus volatility.
A gradient-boosted regressor provides a second-opinion demand forecast on
engineered calendar/lag features; the two are blended.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

try:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    _HAS_SM = True
except Exception:  # pragma: no cover
    _HAS_SM = False

from sklearn.ensemble import GradientBoostingRegressor


def _make_features(values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Lag + calendar features for the GBR demand model."""
    n = len(values)
    X, y = [], []
    for i in range(7, n):
        X.append([
            values[i - 1], values[i - 7],
            np.mean(values[i - 7:i]), np.std(values[i - 7:i]),
            i % 7, i,
        ])
        y.append(values[i])
    return np.array(X), np.array(y)


def forecast_part(rows: list[dict], horizon: int = 30) -> dict:
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    demand = df["demand"].to_numpy(dtype=float)
    lead = df["lead_time_days"].to_numpy(dtype=float)
    dates = df["date"]

    # --- Holt-Winters demand forecast ---
    hw_fc = None
    if _HAS_SM and len(demand) >= 30:
        try:
            model = ExponentialSmoothing(
                demand, trend="add", seasonal="add", seasonal_periods=7,
                initialization_method="estimated",
            ).fit()
            hw_fc = np.maximum(0, model.forecast(horizon))
        except Exception:
            hw_fc = None
    if hw_fc is None:
        # fallback: trend + weekly profile
        last = demand[-28:]
        weekly = np.array([last[i::7].mean() for i in range(7)])
        weekly = weekly / weekly.mean()
        trend = np.polyfit(range(len(demand)), demand, 1)
        base = trend[0] * (len(demand) + np.arange(horizon)) + trend[1]
        hw_fc = np.maximum(0, base * np.tile(weekly, horizon // 7 + 1)[:horizon])

    # --- GBR second-opinion forecast (recursive) ---
    gbr_fc = None
    if len(demand) >= 40:
        X, y = _make_features(demand)
        gbr = GradientBoostingRegressor(n_estimators=120, max_depth=3, learning_rate=0.08)
        gbr.fit(X, y)
        hist = list(demand)
        preds = []
        for step in range(horizon):
            i = len(hist)
            feat = [[hist[-1], hist[-7], np.mean(hist[-7:]), np.std(hist[-7:]), i % 7, i]]
            p = max(0.0, float(gbr.predict(feat)[0]))
            preds.append(p)
            hist.append(p)
        gbr_fc = np.array(preds)

    # blend (favour HW for stability, GBR for responsiveness)
    if gbr_fc is not None:
        blended = 0.6 * hw_fc + 0.4 * gbr_fc
    else:
        blended = hw_fc

    # confidence band from recent residual volatility
    resid_std = float(np.std(demand[-30:])) if len(demand) >= 30 else float(np.std(demand))
    band = 1.96 * resid_std

    # --- lead-time disruption probability ---
    recent_lead = lead[-14:].mean()
    baseline_lead = lead[:60].mean() if len(lead) >= 60 else lead.mean()
    lead_inflation = (recent_lead - baseline_lead) / max(baseline_lead, 1)
    lead_trend = np.polyfit(range(len(lead[-30:])), lead[-30:], 1)[0]
    demand_vol = float(np.std(demand[-30:]) / (np.mean(demand[-30:]) + 1e-9))
    disruption_prob = float(np.clip(
        0.55 * max(0, lead_inflation) + 0.25 * max(0, lead_trend) / 2 + 0.20 * demand_vol,
        0, 1,
    ))

    from datetime import timedelta
    last_date = dates.iloc[-1]
    fc_dates = [(last_date + timedelta(days=i + 1)).date().isoformat() for i in range(horizon)]

    # downsample history for the chart (last 90 days)
    hist_tail = df.tail(90)
    history = [
        {"date": d.date().isoformat(), "demand": round(v, 1)}
        for d, v in zip(hist_tail["date"], hist_tail["demand"])
    ]

    forecast = [
        {
            "date": fc_dates[i],
            "demand": round(float(blended[i]), 1),
            "lower": round(float(max(0, blended[i] - band)), 1),
            "upper": round(float(blended[i] + band), 1),
        }
        for i in range(horizon)
    ]

    return {
        "horizon_days": horizon,
        "history": history,
        "forecast": forecast,
        "disruption_probability": round(disruption_prob, 3),
        "expected_demand_total": round(float(blended.sum()), 0),
        "lead_time_inflation_pct": round(lead_inflation * 100, 1),
        "recent_lead_time": round(float(recent_lead), 1),
        "baseline_lead_time": round(float(baseline_lead), 1),
        "model": "Holt-Winters + GradientBoosting (blended)" if gbr_fc is not None
        else "Holt-Winters",
    }


def commodity_outlook(parts, timeseries) -> list[dict]:
    """Aggregate disruption probability per commodity category."""
    by_comm: dict[str, list[float]] = {}
    for p in parts:
        rows = timeseries.get(p["id"])
        if not rows:
            continue
        fc = forecast_part(rows, horizon=14)
        by_comm.setdefault(p["commodity"], []).append(fc["disruption_probability"])
    out = []
    for comm, probs in by_comm.items():
        out.append({
            "commodity": comm,
            "avg_disruption_prob": round(float(np.mean(probs)), 3),
            "parts_tracked": len(probs),
        })
    out.sort(key=lambda x: x["avg_disruption_prob"], reverse=True)
    return out
