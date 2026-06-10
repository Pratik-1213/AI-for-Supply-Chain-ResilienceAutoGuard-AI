"""
QualityVision — computer-vision defect detection + statistical process control.

Defect detection: we synthesise grayscale part-surface images (good vs.
defective — defects = scratches, cracks, dents, contamination). From each image
we extract lightweight features (intensity stats, edge density via gradient
magnitude, dark-blob ratio, gradient histogram) and train a logistic-regression
classifier. This is a genuine trained model that generalises to unseen images;
it stands in for a CNN while staying dependency-light and CPU-fast.

SPC: given a stream of measurements we compute Cp, Cpk, sigma level, and PPM
against engineering tolerances — the same statistics used on real shop floors.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression

IMG = 64
RNG = np.random.default_rng(7)


# ---------------------------------------------------------------------------
# Synthetic image generation
# ---------------------------------------------------------------------------

def _base_surface(rng) -> np.ndarray:
    """A plausible machined-metal surface: smooth gradient + fine texture."""
    x = np.linspace(0, 1, IMG)
    gx, gy = np.meshgrid(x, x)
    base = 0.45 + 0.15 * gx + 0.1 * np.sin(gy * 6)
    texture = rng.normal(0, 0.025, (IMG, IMG))
    return np.clip(base + texture, 0, 1)


def _add_defect(img: np.ndarray, rng, kind: str | None = None) -> np.ndarray:
    img = img.copy()
    kind = kind or rng.choice(["scratch", "crack", "dent", "contamination"])
    if kind == "scratch":
        y = rng.integers(8, IMG - 8)
        length = rng.integers(20, 50)
        x0 = rng.integers(2, IMG - length - 2)
        thickness = rng.integers(1, 3)
        for t in range(thickness):
            img[y + t, x0:x0 + length] = np.clip(img[y + t, x0:x0 + length] - 0.4, 0, 1)
    elif kind == "crack":
        y, x = rng.integers(10, IMG - 10), rng.integers(10, IMG - 10)
        for _ in range(rng.integers(25, 45)):
            img[np.clip(y, 0, IMG - 1), np.clip(x, 0, IMG - 1)] = 0.05
            y += rng.integers(-1, 2); x += rng.integers(0, 2)
    elif kind == "dent":
        cy, cx = rng.integers(15, IMG - 15), rng.integers(15, IMG - 15)
        r = rng.integers(5, 11)
        yy, xx = np.ogrid[:IMG, :IMG]
        mask = (yy - cy) ** 2 + (xx - cx) ** 2 <= r ** 2
        img[mask] = np.clip(img[mask] - 0.3, 0, 1)
    else:  # contamination
        for _ in range(rng.integers(3, 7)):
            cy, cx = rng.integers(5, IMG - 5), rng.integers(5, IMG - 5)
            r = rng.integers(2, 5)
            yy, xx = np.ogrid[:IMG, :IMG]
            mask = (yy - cy) ** 2 + (xx - cx) ** 2 <= r ** 2
            img[mask] = np.clip(img[mask] + rng.uniform(0.2, 0.4), 0, 1)
    return img


def _features(img: np.ndarray) -> np.ndarray:
    gy, gx = np.gradient(img)
    grad = np.sqrt(gx ** 2 + gy ** 2)
    dark = (img < 0.2).mean()
    bright = (img > 0.85).mean()
    edges = (grad > 0.15).mean()
    hist, _ = np.histogram(grad, bins=6, range=(0, 1), density=True)
    return np.concatenate([
        [img.mean(), img.std(), grad.mean(), grad.std(), grad.max(),
         dark, bright, edges],
        hist,
    ])


@dataclass
class QualityVisionModel:
    clf: LogisticRegression

    def predict_array(self, img: np.ndarray) -> dict:
        feat = _features(img).reshape(1, -1)
        prob = float(self.clf.predict_proba(feat)[0, 1])
        label = "DEFECT" if prob >= 0.5 else "OK"
        # crude localisation: brightest gradient region
        gy, gx = np.gradient(img)
        grad = np.sqrt(gx ** 2 + gy ** 2)
        yy, xx = np.unravel_index(np.argmax(grad), grad.shape)
        return {
            "label": label,
            "defect_probability": round(prob, 4),
            "confidence": round(max(prob, 1 - prob), 4),
            "focus_region": {"x": int(xx), "y": int(yy)} if label == "DEFECT" else None,
        }

    def predict_png_bytes(self, data: bytes) -> dict:
        im = Image.open(io.BytesIO(data)).convert("L").resize((IMG, IMG))
        arr = np.asarray(im, dtype=float) / 255.0
        return self.predict_array(arr)


def train_model(n_per_class: int = 400) -> tuple[QualityVisionModel, dict]:
    rng = np.random.default_rng(7)
    X, y = [], []
    for _ in range(n_per_class):
        X.append(_features(_base_surface(rng))); y.append(0)
        X.append(_features(_add_defect(_base_surface(rng), rng))); y.append(1)
    X = np.array(X); y = np.array(y)
    # held-out split for honest accuracy reporting
    idx = rng.permutation(len(X))
    cut = int(len(X) * 0.8)
    tr, te = idx[:cut], idx[cut:]
    clf = LogisticRegression(max_iter=1000, C=2.0)
    clf.fit(X[tr], y[tr])
    acc = float((clf.predict(X[te]) == y[te]).mean())
    proba = clf.predict_proba(X[te])[:, 1]
    pred = (proba >= 0.5).astype(int)
    tp = int(((pred == 1) & (y[te] == 1)).sum())
    fp = int(((pred == 1) & (y[te] == 0)).sum())
    fn = int(((pred == 0) & (y[te] == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    metrics = {
        "test_accuracy": round(acc, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "train_size": len(tr),
        "test_size": len(te),
    }
    return QualityVisionModel(clf), metrics


def sample_image_png(defective: bool, kind: str | None = None, seed: int | None = None) -> bytes:
    rng = np.random.default_rng(seed)
    img = _base_surface(rng)
    if defective:
        img = _add_defect(img, rng, kind)
    arr = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(arr, mode="L").resize((256, 256), Image.NEAREST)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Statistical Process Control (Cp / Cpk)
# ---------------------------------------------------------------------------

def process_capability(measurements: list[float], lsl: float, usl: float,
                       target: float | None = None) -> dict:
    arr = np.asarray(measurements, dtype=float)
    mu = float(arr.mean())
    sigma = float(arr.std(ddof=1)) if len(arr) > 1 else 1e-9
    sigma = max(sigma, 1e-9)
    cp = (usl - lsl) / (6 * sigma)
    cpu = (usl - mu) / (3 * sigma)
    cpl = (mu - lsl) / (3 * sigma)
    cpk = min(cpu, cpl)
    # PPM out of spec assuming normality
    from math import erf, sqrt
    def cdf(x):
        return 0.5 * (1 + erf((x - mu) / (sigma * sqrt(2))))
    ppm = (cdf(lsl) + (1 - cdf(usl))) * 1_000_000
    sigma_level = 3 * cpk + 1.5  # process sigma (with 1.5 shift convention)

    if cpk >= 1.67:
        verdict = "Excellent (≥1.67)"
    elif cpk >= 1.33:
        verdict = "Capable (≥1.33)"
    elif cpk >= 1.0:
        verdict = "Marginal (≥1.00)"
    else:
        verdict = "Not capable (<1.00)"

    # control chart points
    ucl = mu + 3 * sigma
    lcl = mu - 3 * sigma
    out_of_control = int(((arr > ucl) | (arr < lcl)).sum())

    return {
        "n": len(arr),
        "mean": round(mu, 4),
        "std": round(sigma, 4),
        "lsl": lsl, "usl": usl, "target": target if target is not None else round((lsl + usl) / 2, 4),
        "cp": round(cp, 3),
        "cpk": round(cpk, 3),
        "cpu": round(cpu, 3),
        "cpl": round(cpl, 3),
        "estimated_ppm": round(ppm, 1),
        "sigma_level": round(sigma_level, 2),
        "verdict": verdict,
        "ucl": round(ucl, 4),
        "lcl": round(lcl, 4),
        "out_of_control_points": out_of_control,
        "samples": [round(float(x), 4) for x in arr[:120]],
    }


def demo_measurements(cpk_target: float = 1.4, n: int = 100, seed: int = 3) -> dict:
    """Generate a measurement stream that lands near a target Cpk, with tolerances."""
    rng = np.random.default_rng(seed)
    target, tol = 50.0, 1.5  # nominal 50.0 ± 1.5
    lsl, usl = target - tol, target + tol
    # back out sigma from desired cpk (centred-ish process with small offset)
    sigma = tol / (3 * cpk_target)
    offset = rng.normal(0, sigma * 0.4)
    data = rng.normal(target + offset, sigma, n).tolist()
    return {"measurements": data, "lsl": lsl, "usl": usl, "target": target}
