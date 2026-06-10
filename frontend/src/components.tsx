import React from "react";

export function Card({ title, sub, children, accent, right }: {
  title?: string; sub?: string; children: React.ReactNode; accent?: boolean; right?: React.ReactNode;
}) {
  return (
    <div className={`card${accent ? " accent" : ""}`}>
      {(title || right) && (
        <div className="card-head">
          <div>
            {title && <h3>{title}</h3>}
            {sub && <div className="ch-sub">{sub}</div>}
          </div>
          {right}
        </div>
      )}
      {children}
    </div>
  );
}

export function Kpi({ value, label, icon, color }: {
  value: React.ReactNode; label: string; icon?: string; color: string;
}) {
  return (
    <div className="kpi">
      <div className="bar" style={{ background: color }} />
      <div className="flexbtw">
        <span className="ico">{icon}</span>
      </div>
      <div className="val" style={{ color }}>{value}</div>
      <div className="lbl">{label}</div>
    </div>
  );
}

export function Band({ band }: { band: string }) {
  return <span className={`pill band-${band}`}>{band}</span>;
}

export function Bar({ name, value, max = 1, color = "var(--teal)", fmt }: {
  name: string; value: number; max?: number; color?: string; fmt?: (v: number) => string;
}) {
  const pct = Math.max(2, Math.min(100, (value / max) * 100));
  return (
    <div className="barrow">
      <span className="name">{name}</span>
      <span className="track"><span className="fill" style={{ width: `${pct}%`, background: color }} /></span>
      <span className="num mono">{fmt ? fmt(value) : value}</span>
    </div>
  );
}

export function Loading() {
  return <div className="loading">Loading intelligence…</div>;
}

export function PageHead({ eyebrow, title, desc }: { eyebrow: string; title: string; desc: string }) {
  return (
    <div className="page-head">
      <div className="eyebrow">{eyebrow}</div>
      <h2>{title}</h2>
      <p>{desc}</p>
    </div>
  );
}

export function useAsync<T>(fn: () => Promise<T>, deps: React.DependencyList): {
  data: T | null; loading: boolean; error: string | null;
} {
  const [data, setData] = React.useState<T | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  React.useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    fn()
      .then((d) => alive && setData(d))
      .catch((e) => alive && setError(String(e)))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return { data, loading, error };
}
