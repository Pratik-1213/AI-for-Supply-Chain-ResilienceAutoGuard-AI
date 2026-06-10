import {
  Bar as RBar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import { api } from "../api";
import { Bar, Band, Card, Kpi, Loading, PageHead, useAsync } from "../components";

const BAND_COLORS: Record<string, string> = {
  Critical: "#ef4444", High: "#f59e0b", Medium: "#3b82f6", Low: "#22c55e",
};

export default function Overview() {
  const { data, loading } = useAsync(() => api.overview(), []);
  if (loading || !data) return <Loading />;

  const { risk_summary: rs, impact, line_metrics: lm, commodity_outlook, top_risks, qv_metrics, graph_stats } = data;
  const bandData = Object.entries(rs.band_counts).map(([name, value]) => ({ name, value }));
  const commData = commodity_outlook.map((c) => ({ name: c.commodity, prob: Math.round(c.avg_disruption_prob * 100) }));

  return (
    <>
      <div className="banner">
        <div>
          <div className="eyebrow">ET AUTOTECH HACKATHON 2026 · THEME 1</div>
          <h2>Supply-Chain Control Tower</h2>
          <p>From reactive firefighting to proactive, data-driven resilience — one platform spanning
            risk, forecasting, sourcing, quality and the shop floor for the entire automotive value chain.</p>
        </div>
        <div className="gap">
          <span className="tag">⚡ {graph_stats.suppliers} suppliers</span>
          <span className="tag">🌐 {graph_stats.nodes}-node sourcing graph</span>
          <span className="tag">🔬 {(qv_metrics.precision * 100).toFixed(1)}% defect precision</span>
        </div>
      </div>

      <div className="grid g4">
        <Kpi value={`${impact.downtime_reduction_pct}%`} label="Reduction in supply disruption downtime" icon="📉" color="var(--teal)" />
        <Kpi value={`₹${impact.annual_savings_cr} Cr`} label="Projected annual savings per mid-size OEM" icon="💰" color="var(--amber)" />
        <Kpi value={`${impact.cpk_improvement_pct}%`} label="Improvement in process capability (Cpk)" icon="📐" color="var(--blue)" />
        <Kpi value={`${impact.sourcing_speedup_x}×`} label="Faster alternate-sourcing decisions" icon="⚡" color="var(--purple)" />
      </div>

      <div className="spacer" />

      <div className="grid g4">
        <Kpi value={rs.critical_count} label="Suppliers in Critical risk band" icon="⚠" color="var(--red)" />
        <Kpi value={`₹${rs.spend_at_risk_cr} Cr`} label="Annual spend exposed to high/critical risk" icon="💸" color="var(--amber)" />
        <Kpi value={rs.single_source_at_risk} label="Single-source suppliers at risk" icon="🔗" color="var(--pink)" />
        <Kpi value={`${(lm.oee * 100).toFixed(1)}%`} label="Plant-wide OEE (avail × perf × quality)" icon="🏭" color="var(--green)" />
      </div>

      <div className="spacer" />

      <div className="grid g3">
        <Card title="Supplier Risk Distribution" sub={`${rs.total_suppliers} suppliers · avg risk ${rs.avg_risk}`} accent>
          <ResponsiveContainer width="100%" height={210}>
            <PieChart>
              <Pie data={bandData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={80} paddingAngle={3}>
                {bandData.map((d) => <Cell key={d.name} fill={BAND_COLORS[d.name]} />)}
              </Pie>
              <Tooltip contentStyle={tooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
          <div className="gap" style={{ justifyContent: "center" }}>
            {bandData.map((d) => (
              <span key={d.name} className="stat-inline">
                <span style={{ color: BAND_COLORS[d.name] }}>●</span> {d.name}: <b style={{ fontSize: 13 }}>{d.value}</b>
              </span>
            ))}
          </div>
        </Card>

        <Card title="Commodity Disruption Outlook" sub="Avg 14-day disruption probability by category">
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={commData} layout="vertical" margin={{ left: 30, right: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f3458" horizontal={false} />
              <XAxis type="number" stroke="#8ba0bf" fontSize={11} unit="%" />
              <YAxis type="category" dataKey="name" stroke="#8ba0bf" fontSize={10} width={110} />
              <Tooltip contentStyle={tooltipStyle} formatter={(v) => [`${v}%`, "disruption"]} />
              <RBar dataKey="prob" radius={[0, 5, 5, 0]}>
                {commData.map((d, i) => (
                  <Cell key={i} fill={d.prob > 50 ? "#ef4444" : d.prob > 30 ? "#f59e0b" : "#14b8a6"} />
                ))}
              </RBar>
            </BarChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Plant Health" sub="OEE breakdown & throughput">
          <Bar name="Availability" value={lm.availability} color="var(--teal)" fmt={(v) => `${(v * 100).toFixed(0)}%`} />
          <Bar name="Performance" value={lm.performance} color="var(--blue)" fmt={(v) => `${(v * 100).toFixed(0)}%`} />
          <Bar name="Quality" value={lm.quality} color="var(--green)" fmt={(v) => `${(v * 100).toFixed(1)}%`} />
          <Bar name="OEE" value={lm.oee} color="var(--purple)" fmt={(v) => `${(v * 100).toFixed(1)}%`} />
          <div className="spacer" />
          <div className="detail-grid">
            <span className="k">Throughput / day</span><span className="right mono">{lm.throughput_units_day.toLocaleString()} units</span>
            <span className="k">Avg defect rate</span><span className="right mono">{lm.avg_defect_ppm} PPM</span>
            <span className="k">QV model accuracy</span><span className="right mono">{(qv_metrics.test_accuracy * 100).toFixed(1)}%</span>
          </div>
        </Card>
      </div>

      <div className="spacer" />

      <Card title="Top 5 Suppliers by Live Risk Score" sub="Real-time multi-signal fusion · click RiskRadar for full breakdown">
        <table>
          <thead><tr><th>Supplier</th><th>Region</th><th>Tier</th><th>Commodities</th><th className="right">Risk</th><th>Band</th></tr></thead>
          <tbody>
            {top_risks.map((s) => (
              <tr key={s.supplier_id}>
                <td><b>{s.name}</b></td>
                <td className="muted">{s.region}, {s.country}</td>
                <td>T{s.tier}</td>
                <td className="muted">{s.commodities.slice(0, 2).join(", ")}</td>
                <td className="right mono"><b>{s.risk_score}</b></td>
                <td><Band band={s.risk_band} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </>
  );
}

export const tooltipStyle = {
  background: "#13233f", border: "1px solid #1f3458", borderRadius: 10,
  fontSize: 12, color: "#e8eef7",
};
