"""
SourcingNet — alternate supplier, route & material recommendations.

Builds a supplier knowledge graph (networkx) linking suppliers <-> commodities
<-> regions. For a part whose primary supplier is at risk, it ranks alternate
capable suppliers by a multi-criteria fitness score (low risk, geographic
diversification away from the incumbent, financial health, quality, lead time,
ESG), and surfaces viable material substitutions to reduce commodity dependency.
"""
from __future__ import annotations

import networkx as nx
import numpy as np

from ..data_gen import SUBSTITUTIONS
from . import riskradar


def build_graph(suppliers: list[dict]) -> nx.Graph:
    g = nx.Graph()
    for s in suppliers:
        g.add_node(s["id"], kind="supplier", **{k: s[k] for k in (
            "name", "region", "country", "tier")})
        g.add_node(f"REG::{s['region']}", kind="region")
        g.add_edge(s["id"], f"REG::{s['region']}")
        for c in s["commodities"]:
            g.add_node(f"COM::{c}", kind="commodity")
            g.add_edge(s["id"], f"COM::{c}")
    return g


def _fitness(alt: dict, alt_score: dict, incumbent: dict) -> tuple[float, dict]:
    """Multi-criteria score (higher = better alternate)."""
    risk_term = 1 - alt_score["risk_score"] / 100.0
    geo_div = 1.0 if alt["country"] != incumbent["country"] else 0.4
    # extra reward for moving away from high-geopolitical-risk geographies
    geo_div *= 1.0 if alt["geo_risk"] < incumbent["geo_risk"] else 0.85
    quality = 1 - np.clip(alt["quality_ppm"] / 1200, 0, 1)
    lead = 1 - np.clip(alt["lead_time_days"] / 95, 0, 1)
    fin = alt["financial_health"]
    esg = alt["esg_score"]
    capacity = 1 - max(0, alt["capacity_utilization"] - 0.85) / 0.15

    breakdown = {
        "risk": round(risk_term, 3),
        "geo_diversification": round(geo_div, 3),
        "quality": round(quality, 3),
        "lead_time": round(lead, 3),
        "financial_health": round(fin, 3),
        "esg": round(esg, 3),
        "capacity_headroom": round(float(np.clip(capacity, 0, 1)), 3),
    }
    weights = {
        "risk": 0.28, "geo_diversification": 0.20, "quality": 0.14,
        "lead_time": 0.12, "financial_health": 0.12, "esg": 0.06,
        "capacity_headroom": 0.08,
    }
    fitness = sum(weights[k] * breakdown[k] for k in weights)
    return round(float(fitness) * 100, 1), breakdown


def recommend_alternates(part: dict, suppliers: list[dict], signals: list[dict],
                         top_k: int = 5) -> dict:
    sup_idx = {s["id"]: s for s in suppliers}
    incumbent = sup_idx.get(part["primary_supplier"])
    scored = {s["supplier_id"]: s for s in riskradar.score_all(suppliers, signals)}

    candidates = []
    for sid in part["capable_suppliers"]:
        if sid == part["primary_supplier"]:
            continue
        alt = sup_idx.get(sid)
        if not alt:
            continue
        fit, breakdown = _fitness(alt, scored[sid], incumbent)
        candidates.append({
            "supplier_id": sid,
            "name": alt["name"],
            "region": alt["region"],
            "country": alt["country"],
            "tier": alt["tier"],
            "risk_score": scored[sid]["risk_score"],
            "risk_band": scored[sid]["risk_band"],
            "lead_time_days": alt["lead_time_days"],
            "quality_ppm": alt["quality_ppm"],
            "financial_health": alt["financial_health"],
            "esg_score": alt["esg_score"],
            "fitness_score": fit,
            "fitness_breakdown": breakdown,
            "switching_note": _switching_note(alt, incumbent),
        })
    candidates.sort(key=lambda c: c["fitness_score"], reverse=True)

    substitutions = SUBSTITUTIONS.get(part["commodity"], [])

    return {
        "part_id": part["id"],
        "part_name": part["name"],
        "commodity": part["commodity"],
        "incumbent": {
            "supplier_id": incumbent["id"],
            "name": incumbent["name"],
            "region": incumbent["region"],
            "country": incumbent["country"],
            "risk_score": scored[incumbent["id"]]["risk_score"],
            "risk_band": scored[incumbent["id"]]["risk_band"],
        } if incumbent else None,
        "alternates": candidates[:top_k],
        "material_substitutions": substitutions,
        "diversification_gain": _diversification_gain(incumbent, candidates[:top_k]),
    }


def _switching_note(alt: dict, incumbent: dict | None) -> str:
    notes = []
    if incumbent and alt["country"] != incumbent["country"]:
        notes.append(f"de-risks from {incumbent['country']}")
    if incumbent and alt["lead_time_days"] < incumbent["lead_time_days"]:
        notes.append(f"{round(incumbent['lead_time_days'] - alt['lead_time_days'])}d faster")
    if alt["financial_health"] > 0.8:
        notes.append("strong balance sheet")
    if alt["capacity_utilization"] < 0.8:
        notes.append("spare capacity")
    return "; ".join(notes) if notes else "qualified alternate"


def _diversification_gain(incumbent: dict | None, alternates: list[dict]) -> dict:
    if not incumbent or not alternates:
        return {"countries": 0, "note": "no alternates"}
    countries = {a["country"] for a in alternates}
    countries.discard(incumbent["country"])
    return {
        "incumbent_country": incumbent["country"],
        "alternate_countries": sorted(countries),
        "countries": len(countries),
        "note": f"{len(countries)} alternate geographies reduce single-country exposure",
    }


def graph_stats(suppliers: list[dict]) -> dict:
    g = build_graph(suppliers)
    sup_nodes = [n for n, d in g.nodes(data=True) if d.get("kind") == "supplier"]
    return {
        "nodes": g.number_of_nodes(),
        "edges": g.number_of_edges(),
        "suppliers": len(sup_nodes),
        "commodities": sum(1 for n, d in g.nodes(data=True) if d.get("kind") == "commodity"),
        "regions": sum(1 for n, d in g.nodes(data=True) if d.get("kind") == "region"),
    }
