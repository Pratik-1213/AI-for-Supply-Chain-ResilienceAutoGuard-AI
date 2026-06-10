const BASE = "/api";

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

export const api = {
  health: () => get<Health>("/health"),
  overview: () => get<Overview>("/overview"),
  riskSuppliers: () => get<{ suppliers: SupplierRisk[] }>("/risk/suppliers"),
  riskSupplier: (id: string) => get<SupplierRisk>(`/risk/suppliers/${id}`),
  signals: (limit = 30) => get<{ signals: Signal[] }>(`/risk/signals?limit=${limit}`),
  parts: () => get<{ parts: PartRef[] }>("/parts"),
  forecast: (pid: string, horizon = 30) =>
    get<Forecast>(`/forecast/${pid}?horizon=${horizon}`),
  sourcing: (pid: string) => get<Sourcing>(`/sourcing/${pid}`),
  qualityDetect: (defective: boolean, kind: string, seed: number) =>
    get<Detection>(`/quality/sample/detect?defective=${defective}&kind=${kind}&seed=${seed}`),
  capability: (cpk: number, seed: number) =>
    get<Capability>(`/quality/capability?cpk_target=${cpk}&seed=${seed}`),
  shopEnergy: (pid: string, units: number) =>
    get<Energy>(`/shopfloor/energy/${pid}?planned_units=${units}`),
  inventory: () => get<{ inventory: Inventory[] }>("/shopfloor/inventory"),
  alertsSample: () => get<{ transcript: string }>("/alerts/sample"),
  alertsExtract: (text: string) => post<Extraction>("/alerts/extract", { text }),
  sampleImage: (defective: boolean, kind: string, seed: number) =>
    `${BASE}/quality/sample?defective=${defective}&kind=${kind}&seed=${seed}`,
};

// ---- types ----
export interface Health {
  status: string; data_ready: boolean; suppliers: number; parts: number;
  signals: number; ai_engine: string; nvidia_enabled: boolean; claude_enabled: boolean;
}
export interface Driver { factor: string; value: number; weighted: number; }
export interface Signal {
  id: string; type: string; headline: string; severity: number; date: string;
  region: string; country: string; commodity: string; supplier_name: string;
  decayed_weight?: number;
}
export interface SupplierRisk {
  supplier_id: string; name: string; region: string; country: string; tier: number;
  commodities: string[]; risk_score: number; risk_band: string;
  components: Record<string, number>; top_drivers: Driver[];
  contributing_signals: Signal[]; single_source: boolean; annual_spend_cr: number;
  lat: number; lon: number;
}
export interface RiskSummary {
  total_suppliers: number; avg_risk: number; band_counts: Record<string, number>;
  critical_count: number; spend_at_risk_cr: number; single_source_at_risk: number;
}
export interface Overview {
  risk_summary: RiskSummary; top_risks: SupplierRisk[];
  commodity_outlook: { commodity: string; avg_disruption_prob: number; parts_tracked: number }[];
  line_metrics: { availability: number; performance: number; quality: number; oee: number; avg_defect_ppm: number; throughput_units_day: number };
  qv_metrics: { test_accuracy: number; precision: number; recall: number };
  graph_stats: { nodes: number; edges: number; suppliers: number; commodities: number; regions: number };
  impact: { downtime_reduction_pct: number; annual_savings_cr: number; cpk_improvement_pct: number; sourcing_speedup_x: number };
}
export interface PartRef {
  id: string; name: string; commodity: string; criticality: number; primary_supplier: string;
}
export interface Forecast {
  horizon_days: number;
  history: { date: string; demand: number }[];
  forecast: { date: string; demand: number; lower: number; upper: number }[];
  disruption_probability: number; expected_demand_total: number;
  lead_time_inflation_pct: number; recent_lead_time: number; baseline_lead_time: number;
  model: string; part: { id: string; name: string; commodity: string };
}
export interface Alternate {
  supplier_id: string; name: string; region: string; country: string; tier: number;
  risk_score: number; risk_band: string; lead_time_days: number; quality_ppm: number;
  financial_health: number; esg_score: number; fitness_score: number;
  fitness_breakdown: Record<string, number>; switching_note: string;
}
export interface Sourcing {
  part_id: string; part_name: string; commodity: string;
  incumbent: { supplier_id: string; name: string; region: string; country: string; risk_score: number; risk_band: string } | null;
  alternates: Alternate[];
  material_substitutions: { material: string; feasibility: number; cost_delta: number; perf_delta: number; note: string }[];
  diversification_gain: { incumbent_country: string; alternate_countries: string[]; countries: number; note: string };
}
export interface Detection {
  label: string; defect_probability: number; confidence: number;
  focus_region: { x: number; y: number } | null; truth?: string;
}
export interface Capability {
  n: number; mean: number; std: number; lsl: number; usl: number; target: number;
  cp: number; cpk: number; cpu: number; cpl: number; estimated_ppm: number;
  sigma_level: number; verdict: string; ucl: number; lcl: number;
  out_of_control_points: number; samples: number[];
}
export interface Energy {
  planned_units: number; predicted_kwh_per_unit: number; baseline_kwh_per_unit: number;
  total_kwh: number; estimated_cost_inr: number; co2_tonnes: number; efficiency_gain_pct: number;
}
export interface Inventory {
  part_id: string; part_name: string; avg_daily_demand: number; lead_time_days: number;
  safety_stock: number; reorder_point: number; eoq: number; current_stock_units: number;
  days_of_cover: number; service_level: number; needs_reorder: boolean;
  recommended_order_qty: number; stockout_risk: string;
}
export interface ActionItem {
  task: string; owner: string | null; due_date: string | null;
  priority: string; category: string; linked_entity: string | null;
}
export interface Extraction {
  summary: string; action_items: ActionItem[]; risks_flagged: string[];
  sentiment: string; _engine: string; item_count: number;
  nvidia_enabled: boolean; claude_enabled: boolean; active_engine: string;
}
