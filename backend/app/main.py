"""
AutoGuard AI — FastAPI application.

Exposes the six intelligence modules as a clean REST API consumed by the React
dashboard. Mirrors the PPT's layered architecture: this is the Decision +
Integration layer sitting on top of the AI Intelligence layer (the modules).
"""
from __future__ import annotations

import pickle
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Body, FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from . import store
from .modules import alertbrain, forecastiq, qualityvision, riskradar, shopfloor, sourcingnet

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

app = FastAPI(
    title="AutoGuard AI",
    description="Resilient Automotive Supply Chains & Smart Manufacturing — Theme 1",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_qv_model: qualityvision.QualityVisionModel | None = None


def get_qv_model() -> qualityvision.QualityVisionModel:
    global _qv_model
    if _qv_model is None:
        p = store.DATA_DIR / "qv_model.pkl"
        if p.exists():
            with open(p, "rb") as f:
                _qv_model = pickle.load(f)
        else:
            _qv_model, _ = qualityvision.train_model()
    return _qv_model


@app.get("/api/health")
def health():
    s = store.get_store()
    return {
        "status": "ok",
        "data_ready": s.ready,
        "suppliers": len(s.suppliers),
        "parts": len(s.parts),
        "signals": len(s.signals),
        "ai_engine": alertbrain._active_engine(),
        "nvidia_enabled": bool(alertbrain._nvidia_key()),
        "claude_enabled": bool(alertbrain._anthropic_key()),
    }


# ---------------------------------------------------------------------------
# Overview / KPIs
# ---------------------------------------------------------------------------

@app.get("/api/overview")
def overview():
    s = store.get_store()
    if not s.ready:
        raise HTTPException(503, "Data not seeded. Run: python -m app.seed")
    scored = riskradar.score_all(s.suppliers, s.signals)
    summary = riskradar.portfolio_summary(scored)
    commodity = forecastiq.commodity_outlook(s.parts, s.timeseries)
    line = shopfloor.line_metrics(s.parts, s.timeseries)
    qv_metrics = store.load("qv_metrics", {})
    return {
        "risk_summary": summary,
        "top_risks": scored[:5],
        "commodity_outlook": commodity[:6],
        "line_metrics": line,
        "qv_metrics": qv_metrics,
        "graph_stats": sourcingnet.graph_stats(s.suppliers),
        # headline business-impact figures from the pitch
        "impact": {
            "downtime_reduction_pct": 35,
            "annual_savings_cr": 450,
            "cpk_improvement_pct": 28,
            "sourcing_speedup_x": 4,
        },
    }


# ---------------------------------------------------------------------------
# RiskRadar
# ---------------------------------------------------------------------------

@app.get("/api/risk/suppliers")
def risk_suppliers():
    s = store.get_store()
    return {"suppliers": riskradar.score_all(s.suppliers, s.signals)}


@app.get("/api/risk/suppliers/{sid}")
def risk_supplier(sid: str):
    s = store.get_store()
    sup = s.supplier(sid)
    if not sup:
        raise HTTPException(404, "Supplier not found")
    return riskradar.score_supplier(sup, s.signals)


@app.get("/api/risk/signals")
def risk_signals(limit: int = 30):
    s = store.get_store()
    return {"signals": s.signals[:limit]}


# ---------------------------------------------------------------------------
# ForecastIQ
# ---------------------------------------------------------------------------

@app.get("/api/forecast/{pid}")
def forecast(pid: str, horizon: int = 30):
    s = store.get_store()
    rows = s.timeseries.get(pid)
    part = s.part(pid)
    if not rows or not part:
        raise HTTPException(404, "Part not found")
    result = forecastiq.forecast_part(rows, horizon=min(horizon, 60))
    result["part"] = {"id": part["id"], "name": part["name"], "commodity": part["commodity"]}
    return result


@app.get("/api/forecast/commodity/outlook")
def commodity_outlook():
    s = store.get_store()
    return {"outlook": forecastiq.commodity_outlook(s.parts, s.timeseries)}


# ---------------------------------------------------------------------------
# SourcingNet
# ---------------------------------------------------------------------------

@app.get("/api/sourcing/{pid}")
def sourcing(pid: str, top_k: int = 5):
    s = store.get_store()
    part = s.part(pid)
    if not part:
        raise HTTPException(404, "Part not found")
    return sourcingnet.recommend_alternates(part, s.suppliers, s.signals, top_k=top_k)


# ---------------------------------------------------------------------------
# QualityVision
# ---------------------------------------------------------------------------

@app.post("/api/quality/detect")
async def quality_detect(file: UploadFile = File(...)):
    data = await file.read()
    model = get_qv_model()
    try:
        return model.predict_png_bytes(data)
    except Exception as e:
        raise HTTPException(400, f"Could not process image: {e}")


@app.get("/api/quality/sample")
def quality_sample(defective: bool = False, kind: str | None = None, seed: int = 0):
    """Return a synthetic sample part image (PNG) for the demo."""
    png = qualityvision.sample_image_png(defective, kind, seed)
    return Response(content=png, media_type="image/png")


@app.get("/api/quality/sample/detect")
def quality_sample_detect(defective: bool = False, kind: str | None = None, seed: int = 0):
    """Generate a sample image AND run detection on it (one call for the demo)."""
    import io
    import numpy as np
    from PIL import Image
    png = qualityvision.sample_image_png(defective, kind, seed)
    model = get_qv_model()
    result = model.predict_png_bytes(png)
    result["truth"] = "DEFECT" if defective else "OK"
    return result


@app.get("/api/quality/capability")
def quality_capability(cpk_target: float = 1.4, n: int = 100, seed: int = 3):
    demo = qualityvision.demo_measurements(cpk_target, n, seed)
    return qualityvision.process_capability(
        demo["measurements"], demo["lsl"], demo["usl"], demo["target"])


class CapabilityRequest(BaseModel):
    measurements: list[float]
    lsl: float
    usl: float
    target: float | None = None


@app.post("/api/quality/capability")
def quality_capability_post(req: CapabilityRequest):
    return qualityvision.process_capability(req.measurements, req.lsl, req.usl, req.target)


# ---------------------------------------------------------------------------
# ShopFloorAI
# ---------------------------------------------------------------------------

@app.get("/api/shopfloor/metrics")
def shopfloor_metrics():
    s = store.get_store()
    return shopfloor.line_metrics(s.parts, s.timeseries)


@app.get("/api/shopfloor/energy/{pid}")
def shopfloor_energy(pid: str, planned_units: int = 10000):
    s = store.get_store()
    rows = s.timeseries.get(pid)
    if not rows:
        raise HTTPException(404, "Part not found")
    return shopfloor.energy_forecast(rows, planned_units)


@app.get("/api/shopfloor/inventory")
def shopfloor_inventory(service_level: float = 0.95):
    s = store.get_store()
    out = []
    for p in s.parts:
        rows = s.timeseries.get(p["id"])
        if rows:
            out.append(shopfloor.reorder_analysis(p, rows, service_level))
    out.sort(key=lambda x: (not x["needs_reorder"], x["days_of_cover"]))
    return {"inventory": out}


@app.get("/api/shopfloor/trend/{pid}")
def shopfloor_trend(pid: str):
    s = store.get_store()
    rows = s.timeseries.get(pid)
    if not rows:
        raise HTTPException(404, "Part not found")
    return {"trend": shopfloor.production_trend(rows)}


# ---------------------------------------------------------------------------
# AlertBrain
# ---------------------------------------------------------------------------

class ExtractRequest(BaseModel):
    text: str


@app.post("/api/alerts/extract")
def alerts_extract(req: ExtractRequest = Body(...)):
    if not req.text.strip():
        raise HTTPException(400, "Empty text")
    return alertbrain.extract(req.text)


@app.get("/api/alerts/sample")
def alerts_sample():
    return {"transcript": alertbrain.SAMPLE_TRANSCRIPT}


# ---------------------------------------------------------------------------
# Reference data (for dropdowns etc.)
# ---------------------------------------------------------------------------

@app.get("/api/parts")
def parts():
    s = store.get_store()
    return {"parts": [
        {"id": p["id"], "name": p["name"], "commodity": p["commodity"],
         "criticality": p["criticality"], "primary_supplier": p["primary_supplier"]}
        for p in s.parts
    ]}
