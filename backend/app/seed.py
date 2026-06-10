"""
Seed script: generate synthetic datasets, train the QualityVision model, and
persist everything to disk. Run once before starting the API:

    python -m app.seed
"""
from __future__ import annotations

import pickle
import time

from . import data_gen, store
from .modules import qualityvision


def run() -> None:
    t0 = time.time()
    print("AutoGuard AI — seeding synthetic supply-chain data...")

    suppliers = data_gen.generate_suppliers()
    parts = data_gen.generate_parts(suppliers)
    timeseries = data_gen.generate_timeseries(parts, days=365)
    signals = data_gen.generate_signals(suppliers, parts, n=90)

    store.save("suppliers", suppliers)
    store.save("parts", parts)
    store.save("timeseries", timeseries)
    store.save("signals", signals)
    print(f"  • {len(suppliers)} suppliers, {len(parts)} parts, "
          f"{len(signals)} external signals, "
          f"{sum(len(v) for v in timeseries.values())} time-series rows")

    print("  • training QualityVision defect classifier...")
    model, metrics = qualityvision.train_model(n_per_class=400)
    with open(store.DATA_DIR / "qv_model.pkl", "wb") as f:
        pickle.dump(model, f)
    store.save("qv_metrics", metrics)
    print(f"    accuracy={metrics['test_accuracy']:.3f} "
          f"precision={metrics['precision']:.3f} recall={metrics['recall']:.3f}")

    print(f"Done in {time.time() - t0:.1f}s. Start the API with: "
          f"uvicorn app.main:app --reload --port 8000")


if __name__ == "__main__":
    run()
