# AutoGuard AI

**ET AutoTech Hackathon 2026 — Theme 1: AI for Resilient Automotive Supply Chains & Smart Manufacturing**

An end-to-end intelligence platform that turns reactive supply-chain firefighting into proactive, data-driven resilience for the Indian automotive value chain.

![Theme](https://img.shields.io/badge/Theme-Supply%20Chain%20Resilience-0d9488)
![Stack](https://img.shields.io/badge/Stack-FastAPI%20%2B%20React%20%2B%20scikit--learn-2563eb)

---

## The Six Intelligence Modules

| Module | What it does | AI/ML inside |
|---|---|---|
| **RiskRadar** | Real-time risk detection across suppliers, geographies & materials | Multi-signal weighted fusion + anomaly scoring |
| **ForecastIQ** | Disruption & demand forecasting from live + historical signals | Holt-Winters / gradient-boosted time-series |
| **SourcingNet** | Alternate supplier, route & material-substitution recommendations | Graph nearest-neighbour over a supplier network |
| **QualityVision** | Defect detection on parts + process capability (Cp/Cpk) | Image classifier (logistic-regression on HOG-like features) + SPC stats |
| **ShopFloorAI** | Production, energy & inventory analytics | Regression-based energy/throughput models + reorder logic |
| **AlertBrain** | Action-item extraction from meetings, ERP alerts & logs | Claude API (Opus 4.8) with a fully offline local fallback |

---

## Architecture

```
                 ┌──────────────────────────────────────────────┐
  React + TS  →  │  FastAPI  →  Intelligence Layer (Python ML)   │
  Dashboard      │            ├─ riskradar.py    (signal fusion) │
                 │            ├─ forecastiq.py    (time-series)   │
                 │            ├─ sourcingnet.py   (graph)         │
                 │            ├─ qualityvision.py (CV + SPC)      │
                 │            ├─ shopfloor.py      (regression)   │
                 │            └─ alertbrain.py     (LLM/NLP)      │
                 │                       ↑                        │
                 │            Synthetic auto-supply-chain data    │
                 └──────────────────────────────────────────────┘
```

Mirrors the PPT's four-layer design: **Ingestion → AI Intelligence → Decision → Integration.**

---

## Quick Start

### 1. Backend (Python 3.10+)

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed        # generate synthetic datasets + train models
uvicorn app.main:app --reload --port 8000
```

API docs live at http://localhost:8000/docs

### 2. Frontend (Node 18+)

```bash
cd frontend
npm install
npm run dev
```

Dashboard opens at http://localhost:5173

### One-command run (Windows)

```powershell
./run.ps1
```

---

## AlertBrain & the Claude API (optional)

AlertBrain uses **Claude Opus 4.8** to extract structured action items from unstructured
meeting notes / ERP alerts. To enable it, set an API key:

```bash
# backend/.env
ANTHROPIC_API_KEY=sk-ant-...
```

Without a key, AlertBrain transparently falls back to a local rule-based NLP extractor — the
demo works fully offline.

---

## Project Layout

```
ET Auto/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app + routes
│   │   ├── seed.py            # synthetic data + model training
│   │   ├── data_gen.py        # realistic data generators
│   │   ├── store.py           # in-memory/JSON data store
│   │   └── modules/           # the six intelligence modules
│   ├── data/                  # generated datasets + trained models
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/             # one view per module
│   │   ├── components/
│   │   └── api.ts
│   └── package.json
└── run.ps1
```

---

## Demo Flow (for judges)

1. **Overview** — KPI band mirroring the business-impact model (35% downtime ↓, ₹450 Cr saved).
2. **RiskRadar** — sort suppliers by live risk score; click a supplier to see signal breakdown.
3. **ForecastIQ** — 30-day disruption forecast with confidence band for any part/commodity.
4. **SourcingNet** — pick a high-risk supplier → get ranked alternates + material substitutes.
5. **QualityVision** — run defect detection on a part image; watch Cp/Cpk update live.
6. **ShopFloorAI** — production line throughput, energy forecast, reorder recommendations.
7. **AlertBrain** — paste a meeting transcript → get structured, assignable action items.

---

_Built for ET AutoTech Hackathon 2026. India-first design, global scalability, plug-and-play with existing ERP systems._
