import { useEffect, useState } from "react";
import {
  Area, ComposedChart, CartesianGrid, Line, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { api, Forecast, PartRef } from "../api";
import { Card, Kpi, Loading, PageHead, useAsync } from "../components";
import { tooltipStyle } from "./Overview";

export default function ForecastIQ() {
  const { data: partsData } = useAsync(() => api.parts(), []);
  const [pid, setPid] = useState("PRT-001");
  const [horizon, setHorizon] = useState(30);
  const [fc, setFc] = useState<Forecast | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.forecast(pid, horizon).then(setFc).finally(() => setLoading(false));
  }, [pid, horizon]);

  const parts: PartRef[] = partsData?.parts ?? [];
  const chartData = fc
    ? [
        ...fc.history.map((h) => ({ date: h.date, actual: h.demand })),
        ...fc.forecast.map((f) => ({ date: f.date, forecast: f.demand, lower: f.lower, upper: f.upper, band: [f.lower, f.upper] })),
      ]
    : [];

  const prob = fc ? Math.round(fc.disruption_probability * 100) : 0;
  const probColor = prob > 50 ? "var(--red)" : prob > 25 ? "var(--amber)" : "var(--green)";

  return (
    <>
      <PageHead eyebrow="MODULE 02 · FORECASTIQ"
        title="ML-Driven Disruption & Demand Forecasting"
        desc="Blends Holt-Winters exponential smoothing with a gradient-boosted regressor over engineered lag/calendar features to forecast demand with confidence bands, and derives a disruption probability from lead-time inflation, trend and volatility." />

      <div className="toolbar">
        <label className="fld">Part
          <select value={pid} onChange={(e) => setPid(e.target.value)}>
            {parts.map((p) => <option key={p.id} value={p.id}>{p.name} · {p.commodity}</option>)}
          </select>
        </label>
        <label className="fld">Horizon
          <select value={horizon} onChange={(e) => setHorizon(Number(e.target.value))}>
            {[14, 30, 45, 60].map((h) => <option key={h} value={h}>{h} days</option>)}
          </select>
        </label>
      </div>

      {loading || !fc ? <Loading /> : (
        <>
          <div className="grid g4">
            <Kpi value={`${prob}%`} label="30-day disruption probability" icon="⚠" color={probColor} />
            <Kpi value={`${fc.lead_time_inflation_pct > 0 ? "+" : ""}${fc.lead_time_inflation_pct}%`} label={`Lead-time inflation (now ${fc.recent_lead_time}d vs ${fc.baseline_lead_time}d)`} icon="⏱" color="var(--amber)" />
            <Kpi value={Math.round(fc.expected_demand_total).toLocaleString()} label={`Expected demand over ${fc.horizon_days} days`} icon="📦" color="var(--teal)" />
            <Kpi value={fc.history.length} label="Days of history modelled" icon="📅" color="var(--blue)" />
          </div>

          <div className="spacer" />

          <Card title={`Demand Forecast — ${fc.part.name}`} sub={`Model: ${fc.model} · shaded = 95% confidence band`} accent>
            <ResponsiveContainer width="100%" height={360}>
              <ComposedChart data={chartData} margin={{ left: 10, right: 20, top: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f3458" />
                <XAxis dataKey="date" stroke="#8ba0bf" fontSize={10} minTickGap={40} />
                <YAxis stroke="#8ba0bf" fontSize={11} />
                <Tooltip contentStyle={tooltipStyle} />
                <Area dataKey="band" stroke="none" fill="#14b8a6" fillOpacity={0.12} />
                <Line dataKey="actual" stroke="#8ba0bf" dot={false} strokeWidth={2} name="Actual" />
                <Line dataKey="forecast" stroke="#14b8a6" dot={false} strokeWidth={2.5} name="Forecast" />
              </ComposedChart>
            </ResponsiveContainer>
            <div className="muted" style={{ fontSize: 12 }}>
              Grey = historical actuals · Teal = blended forecast · shaded ribbon = uncertainty.
              {prob > 40 && <span className="hl"> ⚠ Elevated disruption risk — review SourcingNet alternates for this part.</span>}
            </div>
          </Card>
        </>
      )}
    </>
  );
}
