import { useEffect, useState } from "react";
import { api, Extraction } from "../api";
import { Card, Loading, PageHead } from "../components";

const CAT_COLOR: Record<string, string> = {
  Sourcing: "var(--blue)", Quality: "var(--purple)", Production: "var(--green)",
  Logistics: "var(--teal)", Finance: "var(--amber)", Other: "var(--muted)",
};

export default function AlertBrain() {
  const [text, setText] = useState("");
  const [res, setRes] = useState<Extraction | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => { api.alertsSample().then((d) => setText(d.transcript)); }, []);

  function run() {
    if (!text.trim()) return;
    setLoading(true);
    api.alertsExtract(text).then(setRes).finally(() => setLoading(false));
  }

  return (
    <>
      <PageHead eyebrow="MODULE 06 · ALERTBRAIN"
        title="AI Action-Item Extraction"
        desc="Paste any meeting transcript, ERP alert or shop-floor log. AlertBrain extracts structured, assignable action items (owner, due date, priority, category, linked supplier/part), flags risks and gauges sentiment — powered by Claude Opus 4.8, with a fully offline local fallback." />

      <div className="grid g2" style={{ alignItems: "start" }}>
        <Card title="Input — Meeting / ERP / Log" sub="Sample war-room transcript pre-loaded">
          <textarea value={text} onChange={(e) => setText(e.target.value)} />
          <div className="toolbar" style={{ marginTop: 12, marginBottom: 0 }}>
            <button className="btn" onClick={run} disabled={loading}>{loading ? "Extracting…" : "⚡ Extract Action Items"}</button>
            <button className="btn ghost" onClick={() => api.alertsSample().then((d) => setText(d.transcript))}>Reset sample</button>
          </div>
        </Card>

        <Card title="Extracted Intelligence" sub={res ? `Engine: ${res._engine}` : "Run extraction to see results"} accent>
          {loading ? <Loading /> : !res ? (
            <div className="muted" style={{ fontSize: 13, padding: "20px 0" }}>
              Click “Extract Action Items” to parse the transcript into structured tasks.
            </div>
          ) : (
            <>
              <div className="flexbtw" style={{ marginBottom: 12 }}>
                <span className="stat-inline"><b>{res.item_count}</b> action items · <b>{res.risks_flagged.length}</b> risks</span>
                <span className={`tag`}>sentiment: {res.sentiment}</span>
              </div>
              <div className="muted" style={{ fontSize: 12.5, marginBottom: 14 }}>{res.summary}</div>

              {res.action_items.map((it, i) => (
                <div key={i} className="card" style={{ background: "var(--card-2)", boxShadow: "none", marginBottom: 8, padding: 12 }}>
                  <div className="flexbtw">
                    <span className={`prio-${it.priority}`} style={{ fontWeight: 700, fontSize: 12 }}>● {it.priority}</span>
                    <span className="tag" style={{ color: CAT_COLOR[it.category] }}>{it.category}</span>
                  </div>
                  <div style={{ fontSize: 13, margin: "7px 0" }}>{it.task}</div>
                  <div className="gap">
                    {it.owner && <span className="tag">👤 {it.owner}</span>}
                    {it.due_date && <span className="tag">📅 {it.due_date}</span>}
                    {it.linked_entity && <span className="tag">🔗 {it.linked_entity}</span>}
                  </div>
                </div>
              ))}

              {res.risks_flagged.length > 0 && (
                <>
                  <div className="ch-sub" style={{ marginTop: 14 }}>⚠ Risks flagged</div>
                  {res.risks_flagged.map((r, i) => (
                    <div key={i} className="signal-item" style={{ fontSize: 12.5 }}>{r}</div>
                  ))}
                </>
              )}

              {!res.nvidia_enabled && !res.claude_enabled && (
                <div className="muted" style={{ fontSize: 11.5, marginTop: 14 }}>
                  ℹ Running on the local rule-based extractor. Set <code>NVIDIA_API_KEY</code> (recommended, free at build.nvidia.com) or <code>ANTHROPIC_API_KEY</code> in <code>backend/.env</code> to enable AI extraction.
                </div>
              )}
            </>
          )}
        </Card>
      </div>
    </>
  );
}
