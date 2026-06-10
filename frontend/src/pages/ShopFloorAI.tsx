import { useEffect, useState } from "react";
import { api, Energy, Inventory, PartRef } from "../api";
import { Card, Kpi, Loading, PageHead, useAsync } from "../components";

export default function ShopFloorAI() {
  const { data: partsData } = useAsync(() => api.parts(), []);
  const { data: inv, loading: invLoading } = useAsync(() => api.inventory(), []);
  const [pid, setPid] = useState("PRT-001");
  const [units, setUnits] = useState(12000);
  const [energy, setEnergy] = useState<Energy | null>(null);

  useEffect(() => { api.shopEnergy(pid, units).then(setEnergy); }, [pid, units]);
  const parts: PartRef[] = partsData?.parts ?? [];
  const inventory: Inventory[] = inv?.inventory ?? [];
  const reorderCount = inventory.filter((i) => i.needs_reorder).length;

  return (
    <>
      <PageHead eyebrow="MODULE 05 · SHOPFLOORAI"
        title="Production, Energy & Inventory Intelligence"
        desc="Regression models predict energy-per-unit for a planned batch (with cost & CO₂), and classic inventory science (reorder point from demand-during-lead-time + safety stock, plus EOQ) flags exactly which parts to reorder and when." />

      <div className="grid g2">
        <Card title="Energy Forecast per Production Batch" sub="Throughput-aware regression · ₹8.5/kWh, India grid CO₂" accent>
          <div className="toolbar">
            <label className="fld">Part
              <select value={pid} onChange={(e) => setPid(e.target.value)}>
                {parts.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </label>
            <label className="fld">Planned units: {units.toLocaleString()}
              <input type="range" min={2000} max={45000} step={1000} value={units}
                onChange={(e) => setUnits(Number(e.target.value))} style={{ width: 220 }} />
            </label>
          </div>
          {!energy ? <Loading /> : (
            <>
              <div className="grid g2" style={{ gap: 10 }}>
                <Kpi value={Math.round(energy.total_kwh).toLocaleString()} label="Total kWh for batch" color="var(--green)" />
                <Kpi value={`₹${(energy.estimated_cost_inr / 100000).toFixed(2)} L`} label="Estimated energy cost" color="var(--amber)" />
                <Kpi value={`${energy.co2_tonnes} t`} label="CO₂ emissions" color="var(--blue)" />
                <Kpi value={`${energy.predicted_kwh_per_unit}`} label={`kWh/unit (baseline ${energy.baseline_kwh_per_unit})`} color="var(--teal)" />
              </div>
              {energy.efficiency_gain_pct > 0 && (
                <div className="muted" style={{ fontSize: 12.5, marginTop: 12 }}>
                  ⚡ Running this batch size yields <span className="hl">{energy.efficiency_gain_pct}%</span> better energy efficiency vs. average — economy of scale.
                </div>
              )}
            </>
          )}
        </Card>

        <Card title="Plant Snapshot" sub="Key live shop-floor figures">
          {invLoading ? <Loading /> : (
            <div className="grid g2" style={{ gap: 10 }}>
              <Kpi value={inventory.length} label="Parts tracked" color="var(--teal)" />
              <Kpi value={reorderCount} label="Parts needing reorder now" color={reorderCount > 0 ? "var(--red)" : "var(--green)"} />
              <Kpi value={inventory.filter((i) => i.stockout_risk === "High").length} label="High stockout-risk parts" color="var(--amber)" />
              <Kpi value={Math.round(inventory.reduce((a, i) => a + i.avg_daily_demand, 0)).toLocaleString()} label="Total daily demand (units)" color="var(--blue)" />
            </div>
          )}
        </Card>
      </div>

      <div className="spacer" />

      <Card title="Inventory & Reorder Recommendations" sub="Reorder point = demand-during-lead-time + safety stock (95% service level) · EOQ = economic order qty">
        {invLoading ? <Loading /> : (
          <table>
            <thead>
              <tr><th>Part</th><th className="right">Daily demand</th><th className="right">Lead</th>
                <th className="right">Days cover</th><th className="right">Reorder pt</th><th className="right">EOQ</th>
                <th>Stockout risk</th><th>Action</th></tr>
            </thead>
            <tbody>
              {inventory.map((i) => (
                <tr key={i.part_id}>
                  <td><b>{i.part_name}</b></td>
                  <td className="right mono">{i.avg_daily_demand}</td>
                  <td className="right mono">{i.lead_time_days}d</td>
                  <td className="right mono">{i.days_of_cover}d</td>
                  <td className="right mono">{i.reorder_point.toLocaleString()}</td>
                  <td className="right mono">{i.eoq.toLocaleString()}</td>
                  <td><span className={`pill band-${i.stockout_risk === "High" ? "Critical" : i.stockout_risk === "Medium" ? "High" : "Low"}`}>{i.stockout_risk}</span></td>
                  <td>{i.needs_reorder
                    ? <span className="hl">⮕ Order {i.recommended_order_qty.toLocaleString()}</span>
                    : <span className="muted">— hold —</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </>
  );
}
