import { useEffect, useState } from "react";
import { api, PartRef, Sourcing } from "../api";
import { Band, Card, Loading, PageHead, useAsync } from "../components";

export default function SourcingNet() {
  const { data: partsData } = useAsync(() => api.parts(), []);
  const [pid, setPid] = useState("PRT-001");
  const [data, setData] = useState<Sourcing | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.sourcing(pid).then(setData).finally(() => setLoading(false));
  }, [pid]);

  const parts: PartRef[] = partsData?.parts ?? [];

  return (
    <>
      <PageHead eyebrow="MODULE 03 · SOURCINGNET"
        title="Alternate Sourcing & Material Substitution"
        desc="A supplier knowledge-graph ranks qualified alternates by a multi-criteria fitness score — risk, geographic diversification away from the incumbent, quality, lead time, financial health, ESG and capacity headroom — and surfaces viable material substitutions to cut commodity dependency." />

      <div className="toolbar">
        <label className="fld">Part needing alternate sourcing
          <select value={pid} onChange={(e) => setPid(e.target.value)}>
            {parts.map((p) => <option key={p.id} value={p.id}>{p.name} · {p.commodity}</option>)}
          </select>
        </label>
      </div>

      {loading || !data ? <Loading /> : (
        <>
          {data.incumbent && (
            <Card title="Current (Incumbent) Supplier" sub="The supplier we are de-risking">
              <div className="flexbtw">
                <div>
                  <b style={{ fontSize: 16 }}>{data.incumbent.name}</b>
                  <div className="muted" style={{ fontSize: 13, marginTop: 4 }}>
                    {data.incumbent.region}, {data.incumbent.country} · {data.commodity}
                  </div>
                </div>
                <div className="center">
                  <div style={{ fontSize: 26, fontWeight: 800 }}>{data.incumbent.risk_score}</div>
                  <Band band={data.incumbent.risk_band} />
                </div>
              </div>
              <div className="muted" style={{ fontSize: 12.5, marginTop: 12 }}>
                💡 {data.diversification_gain.note} — alternates span {data.diversification_gain.alternate_countries.join(", ") || "n/a"}.
              </div>
            </Card>
          )}

          <div className="spacer" />

          <Card title="Recommended Alternate Suppliers" sub="Ranked by composite fitness score · highest = best switch" accent>
            <table>
              <thead>
                <tr><th>Rank</th><th>Supplier</th><th>Country</th><th className="right">Fitness</th>
                  <th className="right">Risk</th><th className="right">Lead</th><th className="right">PPM</th><th>Why switch</th></tr>
              </thead>
              <tbody>
                {data.alternates.map((a, i) => (
                  <tr key={a.supplier_id}>
                    <td><b style={{ color: i === 0 ? "var(--teal)" : undefined }}>#{i + 1}</b></td>
                    <td><b>{a.name}</b></td>
                    <td className="muted">{a.country}</td>
                    <td className="right mono"><b style={{ color: "var(--teal)" }}>{a.fitness_score}</b></td>
                    <td className="right"><Band band={a.risk_band} /></td>
                    <td className="right mono">{a.lead_time_days}d</td>
                    <td className="right mono">{a.quality_ppm}</td>
                    <td className="muted" style={{ fontSize: 12 }}>{a.switching_note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {data.alternates[0] && (
              <div style={{ marginTop: 14 }}>
                <div className="ch-sub">Fitness breakdown — top recommendation ({data.alternates[0].name})</div>
                <div className="gap">
                  {Object.entries(data.alternates[0].fitness_breakdown).map(([k, v]) => (
                    <span key={k} className="tag">{k.replace(/_/g, " ")}: <b style={{ color: "var(--text)" }}>{(v * 100).toFixed(0)}%</b></span>
                  ))}
                </div>
              </div>
            )}
          </Card>

          <div className="spacer" />

          <Card title="Material / Technology Substitutions" sub={`Reduce dependency on ${data.commodity}`}>
            {data.material_substitutions.length === 0 ? (
              <div className="muted" style={{ fontSize: 13 }}>No qualified substitutions in the knowledge base for this commodity.</div>
            ) : (
              <div className="grid g2">
                {data.material_substitutions.map((m) => (
                  <div key={m.material} className="card" style={{ background: "var(--card-2)", boxShadow: "none" }}>
                    <div className="flexbtw">
                      <b>{m.material}</b>
                      <span className="tag">feasibility {(m.feasibility * 100).toFixed(0)}%</span>
                    </div>
                    <div className="muted" style={{ fontSize: 12.5, margin: "8px 0" }}>{m.note}</div>
                    <div className="gap">
                      <span className="stat-inline">Cost <b style={{ color: m.cost_delta < 0 ? "var(--green)" : "var(--amber)", fontSize: 13 }}>{m.cost_delta > 0 ? "+" : ""}{(m.cost_delta * 100).toFixed(0)}%</b></span>
                      <span className="stat-inline">Performance <b style={{ color: m.perf_delta < 0 ? "var(--amber)" : "var(--green)", fontSize: 13 }}>{m.perf_delta > 0 ? "+" : ""}{(m.perf_delta * 100).toFixed(0)}%</b></span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </>
      )}
    </>
  );
}
