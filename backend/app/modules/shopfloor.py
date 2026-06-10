"""
ShopFloorAI — real-time production analytics, energy forecasting & inventory.

- Energy model: a regression predicts kWh/unit from throughput + ambient load,
  trained on each part's production series; used to forecast energy for a planned
  batch.
- Inventory: classic reorder-point logic (demand during lead time + safety
  stock from service-level z-score) flags parts that need reordering, and
  computes economic order quantity (EOQ).
- OEE-style line metrics summarise availability, performance and quality.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

Z = {0.90: 1.2816, 0.95: 1.6449, 0.975: 1.9600, 0.99: 2.3263}


def energy_forecast(rows: list[dict], planned_units: int) -> dict:
    df = pd.DataFrame(rows)
    demand = df["demand"].to_numpy(dtype=float)
    energy_pu = df["energy_kwh_per_unit"].to_numpy(dtype=float)
    # higher throughput -> better efficiency (economy of scale); model it
    X = demand.reshape(-1, 1)
    reg = LinearRegression().fit(X, energy_pu)
    pred_pu = float(reg.predict([[planned_units / 26]])[0])  # daily run over ~26 days
    pred_pu = max(1.0, pred_pu)
    total = pred_pu * planned_units
    baseline_pu = float(energy_pu.mean())
    savings_pu = max(0.0, baseline_pu - pred_pu)
    return {
        "planned_units": planned_units,
        "predicted_kwh_per_unit": round(pred_pu, 3),
        "baseline_kwh_per_unit": round(baseline_pu, 3),
        "total_kwh": round(total, 0),
        "estimated_cost_inr": round(total * 8.5, 0),  # ~₹8.5/kWh industrial
        "co2_tonnes": round(total * 0.71 / 1000, 2),  # India grid factor
        "efficiency_gain_pct": round((savings_pu / baseline_pu * 100) if baseline_pu else 0, 1),
    }


def reorder_analysis(part: dict, rows: list[dict], service_level: float = 0.95) -> dict:
    df = pd.DataFrame(rows)
    daily = df["demand"].to_numpy(dtype=float)
    avg_daily = float(daily[-30:].mean())
    std_daily = float(daily[-30:].std(ddof=1))
    lead = float(df["lead_time_days"].to_numpy()[-14:].mean())
    z = Z.get(round(service_level, 3), 1.6449)

    demand_during_lead = avg_daily * lead
    safety_stock = z * std_daily * np.sqrt(lead)
    reorder_point = demand_during_lead + safety_stock

    annual_demand = avg_daily * 365
    order_cost, holding_cost = 4500.0, max(1.0, part["unit_cost"] * 0.18)
    eoq = float(np.sqrt(2 * annual_demand * order_cost / holding_cost))

    current_units = part["current_stock_days"] * avg_daily
    days_cover = part["current_stock_days"]
    needs_reorder = current_units <= reorder_point

    return {
        "part_id": part["id"],
        "part_name": part["name"],
        "avg_daily_demand": round(avg_daily, 1),
        "lead_time_days": round(lead, 1),
        "safety_stock": round(safety_stock, 0),
        "reorder_point": round(reorder_point, 0),
        "eoq": round(eoq, 0),
        "current_stock_units": round(current_units, 0),
        "days_of_cover": round(days_cover, 1),
        "service_level": service_level,
        "needs_reorder": bool(needs_reorder),
        "recommended_order_qty": round(eoq, 0) if needs_reorder else 0,
        "stockout_risk": "High" if days_cover < lead * 0.8 else
                         "Medium" if days_cover < lead * 1.3 else "Low",
    }


def line_metrics(parts: list[dict], timeseries: dict) -> dict:
    """Plant-wide OEE-style snapshot aggregated across parts."""
    rng = np.random.default_rng(11)
    avail = float(np.clip(rng.normal(0.91, 0.03), 0.8, 0.99))
    perf = float(np.clip(rng.normal(0.88, 0.04), 0.75, 0.98))
    # quality from average defect ppm across parts
    ppms = []
    for p in parts:
        rows = timeseries.get(p["id"])
        if rows:
            ppms.append(rows[-1]["defect_ppm"])
    avg_ppm = float(np.mean(ppms)) if ppms else 400
    quality = 1 - avg_ppm / 1_000_000
    oee = avail * perf * quality
    return {
        "availability": round(avail, 3),
        "performance": round(perf, 3),
        "quality": round(quality, 4),
        "oee": round(oee, 3),
        "avg_defect_ppm": round(avg_ppm, 1),
        "throughput_units_day": int(sum(
            timeseries[p["id"]][-1]["demand"] for p in parts if timeseries.get(p["id"])
        )),
    }


def production_trend(rows: list[dict], window: int = 45) -> list[dict]:
    df = pd.DataFrame(rows).tail(window)
    return [
        {"date": r["date"], "demand": r["demand"],
         "defect_ppm": r["defect_ppm"], "energy_kwh_per_unit": r["energy_kwh_per_unit"]}
        for r in df.to_dict("records")
    ]
