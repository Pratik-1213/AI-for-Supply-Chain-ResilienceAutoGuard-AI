"""
RiskRadar — real-time supplier risk detection via multi-signal fusion.

Each supplier gets a composite risk score (0-100) built from weighted sub-risks:
geopolitical, financial, operational, quality, logistics, concentration, plus a
live boost from external news/weather/geopolitical signals mapped to the
supplier. The weighting is explainable — every score returns its full breakdown
so procurement teams can see *why* a supplier is flagged.
"""
from __future__ import annotations

from datetime import date

import numpy as np

# weights sum to 1.0 — tunable risk policy
WEIGHTS = {
    "geopolitical": 0.20,
    "financial": 0.20,
    "operational": 0.16,
    "quality": 0.14,
    "logistics": 0.12,
    "concentration": 0.10,
    "live_signals": 0.08,
}


def _signal_pressure(supplier: dict, signals: list[dict]) -> tuple[float, list[dict]]:
    """Aggregate recent external signals that touch this supplier.

    A signal is relevant if it names the supplier, its region/country, or a
    commodity it carries. Recent + severe signals dominate (time-decay).
    """
    today = date.today()
    relevant = []
    score = 0.0
    for s in signals:
        match = False
        if s.get("supplier_id") == supplier["id"]:
            match = True
        elif s.get("region") == supplier["region"] or s.get("country") == supplier["country"]:
            match = True
        elif s.get("commodity") in supplier.get("commodities", []):
            match = True
        if not match:
            continue
        try:
            age = (today - date.fromisoformat(s["date"])).days
        except Exception:
            age = 15
        decay = float(np.exp(-age / 14.0))  # 2-week half-ish life
        contribution = s["severity"] * decay
        score += contribution
        relevant.append({**s, "decayed_weight": round(contribution, 3)})
    # squash to 0-1
    pressure = float(1 - np.exp(-score))
    relevant.sort(key=lambda x: x["decayed_weight"], reverse=True)
    return pressure, relevant[:6]


def score_supplier(supplier: dict, signals: list[dict]) -> dict:
    geo = supplier["geo_risk"]
    fin = 1 - supplier["financial_health"]
    operational = (
        0.5 * (1 - supplier["on_time_delivery"])
        + 0.5 * max(0.0, supplier["capacity_utilization"] - 0.85) / 0.15
    )
    operational = float(np.clip(operational, 0, 1))
    quality = float(np.clip(supplier["quality_ppm"] / 1200.0, 0, 1))
    logistics = supplier["logistics_risk"]
    concentration = (0.7 if supplier["single_source"] else 0.2) + 0.3 * (
        1 if supplier["tier"] == 1 else 0.4
    )
    concentration = float(np.clip(concentration, 0, 1))
    live, contributing = _signal_pressure(supplier, signals)

    components = {
        "geopolitical": geo,
        "financial": fin,
        "operational": operational,
        "quality": quality,
        "logistics": logistics,
        "concentration": concentration,
        "live_signals": live,
    }
    composite = sum(WEIGHTS[k] * v for k, v in components.items())
    score = round(float(composite) * 100, 1)

    if score >= 52:
        band = "Critical"
    elif score >= 40:
        band = "High"
    elif score >= 26:
        band = "Medium"
    else:
        band = "Low"

    # top drivers = weighted contributions, ranked
    drivers = sorted(
        ({"factor": k, "value": round(v, 3), "weighted": round(WEIGHTS[k] * v * 100, 1)}
         for k, v in components.items()),
        key=lambda d: d["weighted"], reverse=True,
    )

    return {
        "supplier_id": supplier["id"],
        "name": supplier["name"],
        "region": supplier["region"],
        "country": supplier["country"],
        "tier": supplier["tier"],
        "commodities": supplier["commodities"],
        "risk_score": score,
        "risk_band": band,
        "components": {k: round(v, 3) for k, v in components.items()},
        "top_drivers": drivers[:3],
        "contributing_signals": contributing,
        "single_source": supplier["single_source"],
        "annual_spend_cr": supplier["annual_spend_cr"],
        "lat": supplier["lat"],
        "lon": supplier["lon"],
    }


def score_all(suppliers: list[dict], signals: list[dict]) -> list[dict]:
    scored = [score_supplier(s, signals) for s in suppliers]
    scored.sort(key=lambda x: x["risk_score"], reverse=True)
    return scored


def portfolio_summary(scored: list[dict]) -> dict:
    if not scored:
        return {}
    bands: dict[str, int] = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    spend_at_risk = 0.0
    for s in scored:
        bands[s["risk_band"]] += 1
        if s["risk_band"] in ("Critical", "High"):
            spend_at_risk += s["annual_spend_cr"]
    scores = [s["risk_score"] for s in scored]
    return {
        "total_suppliers": len(scored),
        "avg_risk": round(float(np.mean(scores)), 1),
        "band_counts": bands,
        "critical_count": bands["Critical"],
        "spend_at_risk_cr": round(spend_at_risk, 1),
        "single_source_at_risk": sum(
            1 for s in scored if s["single_source"] and s["risk_band"] in ("Critical", "High")
        ),
    }
