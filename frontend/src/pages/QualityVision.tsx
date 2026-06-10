import { useEffect, useState } from "react";
import {
  CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { api, Capability, Detection } from "../api";
import { Card, Kpi, Loading, PageHead } from "../components";
import { tooltipStyle } from "./Overview";

const DEFECTS = ["scratch", "crack", "dent", "contamination"];

export default function QualityVision() {
  const [kind, setKind] = useState("scratch");
  const [defective, setDefective] = useState(true);
  const [seed, setSeed] = useState(5);
  const [det, setDet] = useState<Detection | null>(null);
  const [detLoading, setDetLoading] = useState(false);

  const [cpkTarget, setCpkTarget] = useState(1.4);
  const [cap, setCap] = useState<Capability | null>(null);

  const imgUrl = api.sampleImage(defective, kind, seed);

  function runDetection() {
    setDetLoading(true);
    api.qualityDetect(defective, kind, seed).then(setDet).finally(() => setDetLoading(false));
  }

  useEffect(() => { runDetection(); /* eslint-disable-next-line */ }, [defective, kind, seed]);
  useEffect(() => { api.capability(cpkTarget, 3).then(setCap); }, [cpkTarget]);

  const chartData = cap?.samples.map((v, i) => ({ i: i + 1, v })) ?? [];

  return (
    <>
      <PageHead eyebrow="MODULE 04 · QUALITYVISION"
        title="Computer-Vision Defect Detection & Process Capability"
        desc="A trained image classifier inspects part surfaces for scratches, cracks, dents and contamination, while live SPC computes Cp, Cpk, sigma level and PPM against engineering tolerances — the core of smart-manufacturing quality." />

      <div className="grid g2">
        <Card title="Defect Detection" sub="Generate a synthetic part image → classifier runs automatically" accent>
          <div className="toolbar">
            <button className={`btn ${defective ? "" : "ghost"}`} onClick={() => setDefective(true)}>Defective</button>
            <button className={`btn ${defective ? "ghost" : ""}`} onClick={() => setDefective(false)}>Good</button>
            <select value={kind} onChange={(e) => setKind(e.target.value)} disabled={!defective}>
              {DEFECTS.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
            <button className="btn ghost" onClick={() => setSeed((s) => s + 1)}>↻ New sample</button>
          </div>

          <div className="grid g2" style={{ alignItems: "start" }}>
            <div className="imgbox">
              <img src={imgUrl} alt="part surface" key={imgUrl} />
            </div>
            <div>
              {detLoading || !det ? <div className="loading">Inspecting…</div> : (
                <>
                  <div className="ch-sub">Classifier verdict</div>
                  <div style={{ fontSize: 34, fontWeight: 800 }} className={`verdict-${det.label}`}>
                    {det.label === "DEFECT" ? "⛔ DEFECT" : "✓ OK"}
                  </div>
                  <div className="detail-grid" style={{ marginTop: 14 }}>
                    <span className="k">Defect probability</span><span className="right mono">{(det.defect_probability * 100).toFixed(1)}%</span>
                    <span className="k">Confidence</span><span className="right mono">{(det.confidence * 100).toFixed(1)}%</span>
                    <span className="k">Ground truth</span><span className="right mono">{det.truth}</span>
                    <span className="k">Prediction</span>
                    <span className="right mono" style={{ color: det.label === det.truth ? "var(--green)" : "var(--red)" }}>
                      {det.label === det.truth ? "✓ correct" : "✗ miss"}
                    </span>
                  </div>
                  {det.focus_region && (
                    <div className="muted" style={{ fontSize: 12, marginTop: 10 }}>
                      Anomaly localised near pixel ({det.focus_region.x}, {det.focus_region.y}).
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </Card>

        <Card title="Process Capability (Cp / Cpk)" sub="Live SPC against tolerance limits · nominal 50.0 ± 1.5">
          <div className="toolbar">
            <label className="fld">Process capability target
              <select value={cpkTarget} onChange={(e) => setCpkTarget(Number(e.target.value))}>
                {[0.9, 1.1, 1.33, 1.5, 1.67, 2.0].map((c) => <option key={c} value={c}>Cpk ≈ {c}</option>)}
              </select>
            </label>
          </div>
          {!cap ? <Loading /> : (
            <>
              <div className="grid g4" style={{ gap: 10 }}>
                <Kpi value={cap.cpk} label="Cpk" color={cap.cpk >= 1.33 ? "var(--green)" : cap.cpk >= 1 ? "var(--amber)" : "var(--red)"} />
                <Kpi value={cap.cp} label="Cp" color="var(--blue)" />
                <Kpi value={cap.sigma_level} label="Sigma level" color="var(--purple)" />
                <Kpi value={Math.round(cap.estimated_ppm).toLocaleString()} label="Est. PPM out-of-spec" color="var(--amber)" />
              </div>
              <div className="muted" style={{ fontSize: 12.5, margin: "10px 0" }}>
                Verdict: <span className="hl">{cap.verdict}</span> · mean {cap.mean} · σ {cap.std} · {cap.out_of_control_points} out-of-control points
              </div>
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={chartData} margin={{ left: 0, right: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1f3458" />
                  <XAxis dataKey="i" stroke="#8ba0bf" fontSize={10} />
                  <YAxis stroke="#8ba0bf" fontSize={10} domain={[cap.lsl - 0.5, cap.usl + 0.5]} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <ReferenceLine y={cap.usl} stroke="#ef4444" strokeDasharray="4 4" label={{ value: "USL", fill: "#ef4444", fontSize: 10 }} />
                  <ReferenceLine y={cap.lsl} stroke="#ef4444" strokeDasharray="4 4" label={{ value: "LSL", fill: "#ef4444", fontSize: 10 }} />
                  <ReferenceLine y={cap.target} stroke="#22c55e" strokeDasharray="2 2" />
                  <Line dataKey="v" stroke="#14b8a6" dot={false} strokeWidth={1.6} />
                </LineChart>
              </ResponsiveContainer>
            </>
          )}
        </Card>
      </div>
    </>
  );
}
