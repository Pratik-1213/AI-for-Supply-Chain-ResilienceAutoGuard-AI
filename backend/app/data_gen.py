"""
Synthetic but realistic data generators for the AutoGuard AI platform.

Everything is seeded so the demo is deterministic and reproducible. The data is
modelled on a real Indian-OEM multi-tier automotive supply chain: ~60 suppliers
across geographies, ~30 parts/commodities, daily time-series of demand, lead
times, defect rates, energy use, and a feed of external risk signals (news,
weather, geopolitical, financial).
"""
from __future__ import annotations

import math
from datetime import date, timedelta

import numpy as np

SEED = 42

# ---------------------------------------------------------------------------
# Reference dimensions
# ---------------------------------------------------------------------------

REGIONS = [
    # (region, country, base_geopolitical_risk 0-1, logistics_risk 0-1)
    ("Maharashtra", "India", 0.10, 0.15),
    ("Tamil Nadu", "India", 0.10, 0.18),
    ("Gujarat", "India", 0.12, 0.20),
    ("Haryana", "India", 0.11, 0.16),
    ("Karnataka", "India", 0.10, 0.17),
    ("Guangdong", "China", 0.62, 0.45),
    ("Jiangsu", "China", 0.60, 0.42),
    ("Taiwan", "Taiwan", 0.78, 0.55),
    ("Bavaria", "Germany", 0.22, 0.30),
    ("Aichi", "Japan", 0.20, 0.38),
    ("Gyeonggi", "South Korea", 0.35, 0.40),
    ("Selangor", "Malaysia", 0.30, 0.35),
    ("Michigan", "USA", 0.25, 0.33),
]

COMMODITIES = [
    # (commodity, category, base_volatility 0-1, china_dependency 0-1)
    ("Lithium-ion cells", "Energy", 0.55, 0.72),
    ("Rare-earth magnets", "Metals", 0.62, 0.85),
    ("Semiconductor MCUs", "Electronics", 0.70, 0.60),
    ("Aluminium alloy", "Metals", 0.40, 0.30),
    ("Steel (HSLA)", "Metals", 0.35, 0.25),
    ("Copper wiring", "Metals", 0.45, 0.40),
    ("Wiring harness", "Electronics", 0.30, 0.45),
    ("Tyres / rubber", "Polymers", 0.38, 0.20),
    ("Glass", "Materials", 0.22, 0.30),
    ("Brake friction material", "Materials", 0.28, 0.35),
    ("Power electronics (IGBT)", "Electronics", 0.66, 0.58),
    ("Cobalt", "Metals", 0.72, 0.55),
]

PART_TEMPLATES = [
    # (part name, commodity index, criticality 0-1, base_cpk target)
    ("EV Battery Module", 0, 0.95, 1.67),
    ("Traction Motor", 1, 0.92, 1.50),
    ("ECU / Controller", 2, 0.90, 1.33),
    ("BMS Board", 2, 0.88, 1.33),
    ("Body Panel (Al)", 3, 0.55, 1.33),
    ("Chassis Frame", 4, 0.85, 1.50),
    ("Wiring Harness Assy", 6, 0.70, 1.33),
    ("Brake Caliper", 9, 0.82, 1.50),
    ("Windshield", 8, 0.45, 1.33),
    ("Drive Inverter", 10, 0.90, 1.50),
    ("Tyre Set", 7, 0.50, 1.33),
    ("Charging Connector", 5, 0.78, 1.33),
]

SUPPLIER_NAMES = [
    "Bharat Forge", "Motherson Sumi", "Bosch India", "Sona Comstar", "Endurance Tech",
    "Sundram Fasteners", "Minda Industries", "Amara Raja", "Exide Industries", "Lumax Auto",
    "Wabco India", "Mahle Behr", "Continental AG", "ZF Friedrichshafen", "Denso Corp",
    "CATL", "BYD Components", "Panasonic Energy", "Samsung SDI", "LG Energy",
    "TSMC", "Infineon", "STMicro", "Nexteer", "Schaeffler",
    "Hyundai Mobis", "Aisin Seiki", "Valeo", "Magna Intl", "Faurecia",
    "Hindalco", "Tata Steel", "JSW Steel", "Hindustan Copper", "Vedanta",
    "Ceat Tyres", "MRF", "Apollo Tyres", "Saint-Gobain", "Asahi Glass",
    "Brembo", "Mando Corp", "Hella", "Marelli", "Aptiv",
    "Yazaki", "Sumitomo Wiring", "Leoni AG", "Furukawa", "Delphi Tech",
    "Vishay", "Murata", "TDK", "Rohm Semi", "Onsemi",
    "Umicore", "Glencore Cobalt", "Ganfeng Lithium", "Albemarle", "Livent",
]


def _rng():
    return np.random.default_rng(SEED)


def generate_suppliers() -> list[dict]:
    rng = _rng()
    suppliers = []
    for i, name in enumerate(SUPPLIER_NAMES):
        region, country, geo_risk, log_risk = REGIONS[i % len(REGIONS)]
        # which commodities this supplier provides (1-3)
        n_comm = int(rng.integers(1, 4))
        comm_idx = sorted(rng.choice(len(COMMODITIES), size=n_comm, replace=False).tolist())
        # financial health: a latent score that drives many signals
        fin_health = float(np.clip(rng.normal(0.72, 0.16), 0.2, 0.98))
        on_time = float(np.clip(rng.normal(0.90, 0.07), 0.55, 0.995))
        quality_ppm = float(np.clip(rng.normal(420, 280), 20, 1500))  # defects per million
        lead_days = float(np.clip(rng.normal(28 + geo_risk * 30, 6), 7, 95))
        capacity_util = float(np.clip(rng.normal(0.78, 0.12), 0.4, 0.99))
        single_source = bool(rng.random() < 0.28)
        suppliers.append(
            {
                "id": f"SUP-{i+1:03d}",
                "name": name,
                "region": region,
                "country": country,
                "tier": int(rng.choice([1, 1, 1, 2, 2, 3], p=[0.25, 0.2, 0.15, 0.2, 0.12, 0.08])),
                "commodities": [COMMODITIES[c][0] for c in comm_idx],
                "commodity_idx": comm_idx,
                "geo_risk": round(geo_risk, 3),
                "logistics_risk": round(log_risk, 3),
                "financial_health": round(fin_health, 3),
                "on_time_delivery": round(on_time, 3),
                "quality_ppm": round(quality_ppm, 1),
                "lead_time_days": round(lead_days, 1),
                "capacity_utilization": round(capacity_util, 3),
                "single_source": single_source,
                "annual_spend_cr": round(float(np.clip(rng.gamma(2.0, 18), 2, 220)), 1),
                "esg_score": round(float(np.clip(rng.normal(0.65, 0.15), 0.2, 0.95)), 3),
                "lat": round(8 + float(rng.random()) * 40, 3),
                "lon": round(68 + float(rng.random()) * 70, 3),
            }
        )
    return suppliers


def generate_parts(suppliers: list[dict]) -> list[dict]:
    rng = _rng()
    parts = []
    for i, (pname, comm_i, crit, cpk_target) in enumerate(PART_TEMPLATES):
        commodity = COMMODITIES[comm_i][0]
        # suppliers that can make this part = those carrying the commodity
        capable = [s["id"] for s in suppliers if comm_i in s["commodity_idx"]]
        if not capable:
            capable = [suppliers[i % len(suppliers)]["id"]]
        primary = capable[int(rng.integers(0, len(capable)))]
        parts.append(
            {
                "id": f"PRT-{i+1:03d}",
                "name": pname,
                "commodity": commodity,
                "commodity_idx": comm_i,
                "criticality": round(crit, 3),
                "cpk_target": cpk_target,
                "primary_supplier": primary,
                "capable_suppliers": capable,
                "monthly_demand": int(rng.integers(2000, 45000)),
                "unit_cost": round(float(np.clip(rng.gamma(2.2, 1400), 200, 90000)), 0),
                "current_stock_days": round(float(np.clip(rng.normal(18, 9), 1, 60)), 1),
            }
        )
    return parts


def generate_timeseries(parts: list[dict], days: int = 365) -> dict[str, list[dict]]:
    """Daily series per part: demand, lead time, defect ppm, energy/unit."""
    rng = _rng()
    today = date.today()
    series: dict[str, list[dict]] = {}
    for p in parts:
        base = p["monthly_demand"] / 30.0
        vol = COMMODITIES[p["commodity_idx"]][2]
        rows = []
        # inject a disruption event for some parts to make forecasting meaningful
        disrupt_start = int(rng.integers(days - 120, days - 30)) if rng.random() < 0.5 else None
        for d in range(days):
            dt = today - timedelta(days=days - 1 - d)
            # seasonality: weekly + annual
            weekly = 1 + 0.12 * math.sin(2 * math.pi * (d % 7) / 7)
            annual = 1 + 0.20 * math.sin(2 * math.pi * d / 365)
            trend = 1 + 0.0006 * d  # slow growth
            noise = rng.normal(1.0, vol * 0.18)
            demand = base * weekly * annual * trend * max(0.3, noise)
            lead = COMMODITIES[p["commodity_idx"]][2] * 20 + 22 + rng.normal(0, 3)
            defect = max(2.0, rng.normal(360, 140) * (1 + p["criticality"] * 0.3))
            energy = rng.normal(3.4, 0.5) * (1 + p["criticality"] * 0.2)  # kWh/unit
            if disrupt_start is not None and d >= disrupt_start:
                ramp = min(1.0, (d - disrupt_start) / 20.0)
                lead *= 1 + 0.8 * ramp
                defect *= 1 + 0.5 * ramp
                demand *= 1 - 0.15 * ramp  # supply-constrained
            rows.append(
                {
                    "date": dt.isoformat(),
                    "demand": round(float(max(0, demand)), 1),
                    "lead_time_days": round(float(max(3, lead)), 1),
                    "defect_ppm": round(float(defect), 1),
                    "energy_kwh_per_unit": round(float(max(1.0, energy)), 3),
                }
            )
        series[p["id"]] = rows
    return series


# ---------------------------------------------------------------------------
# External risk signals (news / weather / geopolitical / financial)
# ---------------------------------------------------------------------------

SIGNAL_TEMPLATES = [
    ("geopolitical", "Export curbs on {commodity} announced in {country}", 0.85),
    ("geopolitical", "New tariff regime affecting {country} auto imports", 0.6),
    ("weather", "Cyclone warning disrupts {region} port operations", 0.7),
    ("weather", "Flooding halts production in {region}", 0.65),
    ("logistics", "Container shortage spikes freight on {region} lanes", 0.5),
    ("logistics", "Port congestion delays {commodity} shipments", 0.55),
    ("financial", "{supplier} credit rating downgraded", 0.75),
    ("financial", "{supplier} reports liquidity stress in quarterly filing", 0.7),
    ("demand", "OEM raises {part} volume guidance by 18%", 0.45),
    ("labour", "Labour strike threatens {region} component plants", 0.6),
    ("regulatory", "New AIS emission norm impacts {commodity} sourcing", 0.4),
    ("supply", "{commodity} spot price jumps 22% week-on-week", 0.65),
]


def generate_signals(suppliers, parts, n: int = 80) -> list[dict]:
    rng = _rng()
    today = date.today()
    signals = []
    for i in range(n):
        kind, tmpl, sev = SIGNAL_TEMPLATES[int(rng.integers(0, len(SIGNAL_TEMPLATES)))]
        sup = suppliers[int(rng.integers(0, len(suppliers)))]
        part = parts[int(rng.integers(0, len(parts)))]
        comm = COMMODITIES[int(rng.integers(0, len(COMMODITIES)))][0]
        region, country, _, _ = REGIONS[int(rng.integers(0, len(REGIONS)))]
        text = tmpl.format(
            commodity=comm, country=country, region=region,
            supplier=sup["name"], part=part["name"],
        )
        days_ago = int(rng.integers(0, 30))
        severity = float(np.clip(sev + rng.normal(0, 0.12), 0.1, 0.99))
        signals.append(
            {
                "id": f"SIG-{i+1:04d}",
                "type": kind,
                "headline": text,
                "severity": round(severity, 3),
                "date": (today - timedelta(days=days_ago)).isoformat(),
                "region": region,
                "country": country,
                "commodity": comm,
                "supplier_id": sup["id"],
                "supplier_name": sup["name"],
            }
        )
    # newest first
    signals.sort(key=lambda s: s["date"], reverse=True)
    return signals


# ---------------------------------------------------------------------------
# Material substitution knowledge graph (commodity -> alternatives)
# ---------------------------------------------------------------------------

SUBSTITUTIONS = {
    "Rare-earth magnets": [
        {"material": "Ferrite magnets", "feasibility": 0.72, "cost_delta": -0.30,
         "perf_delta": -0.18, "note": "Lower energy density; viable for non-traction motors"},
        {"material": "Induction (magnet-free) motor", "feasibility": 0.65, "cost_delta": 0.10,
         "perf_delta": -0.05, "note": "Eliminates rare-earth dependency entirely"},
    ],
    "Lithium-ion cells": [
        {"material": "LFP chemistry", "feasibility": 0.88, "cost_delta": -0.15,
         "perf_delta": -0.10, "note": "Cobalt-free, safer, lower energy density"},
        {"material": "Sodium-ion cells", "feasibility": 0.55, "cost_delta": -0.25,
         "perf_delta": -0.22, "note": "Emerging; reduces lithium dependency"},
    ],
    "Semiconductor MCUs": [
        {"material": "Alternate-node MCU (28nm)", "feasibility": 0.80, "cost_delta": 0.05,
         "perf_delta": -0.03, "note": "Requalification needed; better availability"},
        {"material": "FPGA-based controller", "feasibility": 0.50, "cost_delta": 0.35,
         "perf_delta": 0.10, "note": "Flexible but higher BOM cost"},
    ],
    "Aluminium alloy": [
        {"material": "High-strength steel", "feasibility": 0.78, "cost_delta": -0.20,
         "perf_delta": -0.08, "note": "Heavier; affects range on EVs"},
        {"material": "Composite (SMC)", "feasibility": 0.45, "cost_delta": 0.40,
         "perf_delta": 0.12, "note": "Lightweight, higher tooling cost"},
    ],
    "Cobalt": [
        {"material": "LFP (cobalt-free)", "feasibility": 0.85, "cost_delta": -0.18,
         "perf_delta": -0.10, "note": "Removes cobalt supply risk"},
        {"material": "High-nickel NMC811", "feasibility": 0.70, "cost_delta": -0.08,
         "perf_delta": 0.05, "note": "Reduces cobalt content significantly"},
    ],
    "Copper wiring": [
        {"material": "Aluminium wiring", "feasibility": 0.68, "cost_delta": -0.35,
         "perf_delta": -0.12, "note": "Larger gauge needed; weight tradeoff"},
    ],
    "Power electronics (IGBT)": [
        {"material": "SiC MOSFET", "feasibility": 0.75, "cost_delta": 0.25,
         "perf_delta": 0.20, "note": "Higher efficiency, premium cost"},
    ],
}
