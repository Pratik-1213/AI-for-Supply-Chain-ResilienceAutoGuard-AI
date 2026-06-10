import { useState } from "react";
import { api, SupplierRisk } from "../api";
import { Bar, Band, Card, Loading, PageHead, useAsync } from "../components";

const FACTOR_COLOR: Record<string, string> = {
  geopolitical: "#ef4444", financial: "#f59e0b", operational: "#3b82f6",
  quality: "#8b5cf6", logistics: "#14b8a6", concentration: "#f472b6", live_signals: "#22c55e",
};

export default function RiskRadar() {
  const { data, loading } = useAsync(() => api.riskSuppliers(), []);
  const [sel, setSel] = useState<SupplierRisk | null>(null);
  const [filter, setFilter] = useState("All");
  if (loading || !data) return <Loading />;

  const suppliers = filter === "All" ? data.suppliers : data.suppliers.filter((s) => s.risk_band === filter);
  const active = sel ?? data.suppliers[0];

  return (
    <>
      <PageHead eyebrow="MODULE 01 · RISKRADAR"
        title="Real-Time Supplier Risk Detection"
        desc="Every supplier scored 0–100 by fusing seven weighted risk dimensions plus live, time-decayed external signals (news, weather, geopolitical, financial). Fully explainable — click any supplier to see why it's flagged." />

      <div className="toolbar">
        <span className="muted">Filter band:</span>
        {["All", "Critical", "High", "Medium", "Low"].map((b) => (
          <button key={b} className={`btn ${filter === b ? "" : "ghost"}`} onClick={() => setFilter(b)}>{b}</button>
        ))}
      </div>

      <div className="grid" style={{ gridTemplateColumns: "1.6fr 1fr" }}>
        <Card title={`Supplier Risk Register (${suppliers.length})`} sub="Sorted by composite risk · click a row">
          <div style={{ maxHeight: 560, overflowY: "auto" }}>
            <table>
              <thead><tr><th>Supplier</th><th>Country</th><th className="right">Risk</th><th>Band</th><th>Top driver</th></tr></thead>
              <tbody>
                {suppliers.map((s) => (
                  <tr key={s.supplier_id} className={active?.supplier_id === s.supplier_id ? "selected" : ""}
                    onClick={() => setSel(s)}>
                    <td><b>{s.name}</b>{s.single_source && <span className="tag" style={{ marginLeft: 6 }}>single-source</span>}</td>
                    <td className="muted">{s.country}</td>
                    <td className="right mono"><b>{s.risk_score}</b></td>
                    <td><Band band={s.risk_band} /></td>
                    <td className="muted">{s.top_drivers[0]?.factor}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <div className="grid" style={{ gridTemplateColumns: "1fr" }}>
          <Card title={active.name} sub={`${active.region}, ${active.country} · Tier ${active.tier} · ₹${active.annual_spend_cr} Cr spend`} accent
            right={<Band band={active.risk_band} />}>
            <div className="flexbtw" style={{ marginBottom: 14 }}>
              <span className="stat-inline">Composite risk</span>
              <span style={{ fontSize: 30, fontWeight: 800, color: FACTOR_COLOR[active.top_drivers[0]?.factor] || "var(--teal)" }}>
                {active.risk_score}<span style={{ fontSize: 14, color: "var(--muted)" }}>/100</span>
              </span>
            </div>
            <div className="ch-sub">Risk component breakdown (weighted)</div>
            {Object.entries(active.components).map(([k, v]) => (
              <Bar key={k} name={k.replace("_", " ")} value={v} color={FACTOR_COLOR[k]} fmt={(x) => `${(x * 100).toFixed(0)}%`} />
            ))}
            <div className="gap" style={{ marginTop: 12 }}>
              {active.commodities.map((c) => <span key={c} className="tag">{c}</span>)}
            </div>
          </Card>

          <Card title="Contributing Live Signals" sub="Recent external events mapped to this supplier (time-decayed)">
            {active.contributing_signals.length === 0 && <div className="muted" style={{ fontSize: 13 }}>No active external signals.</div>}
            {active.contributing_signals.map((sig) => (
              <div className="signal-item" key={sig.id}>
                <div>{sig.headline}</div>
                <div className="meta">
                  <span className="tag" style={{ fontSize: 10 }}>{sig.type}</span>{" "}
                  severity {(sig.severity * 100).toFixed(0)}% · weight {((sig.decayed_weight ?? 0) * 100).toFixed(0)}% · {sig.date}
                </div>
              </div>
            ))}
          </Card>
        </div>
      </div>
    </>
  );
}
