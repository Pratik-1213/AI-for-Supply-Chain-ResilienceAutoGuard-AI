import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { api } from "./api";
import { useAsync } from "./components";
import Overview from "./pages/Overview";
import RiskRadar from "./pages/RiskRadar";
import ForecastIQ from "./pages/ForecastIQ";
import SourcingNet from "./pages/SourcingNet";
import QualityVision from "./pages/QualityVision";
import ShopFloorAI from "./pages/ShopFloorAI";
import AlertBrain from "./pages/AlertBrain";

const NAV = [
  { to: "/overview", label: "Overview", icon: "▦", dot: "var(--teal)" },
  { to: "/riskradar", label: "RiskRadar", icon: "⚠", dot: "var(--amber)" },
  { to: "/forecastiq", label: "ForecastIQ", icon: "📈", dot: "var(--teal)" },
  { to: "/sourcingnet", label: "SourcingNet", icon: "🌐", dot: "var(--blue)" },
  { to: "/qualityvision", label: "QualityVision", icon: "🔬", dot: "var(--purple)" },
  { to: "/shopfloorai", label: "ShopFloorAI", icon: "🏭", dot: "var(--green)" },
  { to: "/alertbrain", label: "AlertBrain", icon: "🔔", dot: "var(--pink)" },
];

export default function App() {
  const { data: health } = useAsync(() => api.health(), []);
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="logo">A</div>
          <div>
            <h1>AutoGuard AI</h1>
            <div className="sub">SUPPLY CHAIN RESILIENCE</div>
          </div>
        </div>
        <nav className="nav">
          {NAV.map((n) => (
            <NavLink key={n.to} to={n.to} className={({ isActive }) => (isActive ? "active" : "")}>
              <span className="nav-icon">{n.icon}</span>
              <span>{n.label}</span>
              <span className="dot" style={{ background: n.dot, marginLeft: "auto" }} />
            </NavLink>
          ))}
        </nav>
        <div className="footer">
          <span className={`badge-ai${(health?.nvidia_enabled || health?.claude_enabled) ? "" : " off"}`}>
            {health?.nvidia_enabled
              ? "● NVIDIA NIM"
              : health?.claude_enabled
              ? "● Claude"
              : "● Local fallback"}
          </span>
          <div style={{ marginTop: 10 }}>
            {health ? `${health.suppliers} suppliers · ${health.parts} parts · ${health.signals} signals` : "…"}
          </div>
          <div style={{ marginTop: 6 }}>ET AutoTech Hackathon 2026 · Theme 1</div>
        </div>
      </aside>
      <main className="main">
        <Routes>
          <Route path="/" element={<Navigate to="/overview" replace />} />
          <Route path="/overview" element={<Overview />} />
          <Route path="/riskradar" element={<RiskRadar />} />
          <Route path="/forecastiq" element={<ForecastIQ />} />
          <Route path="/sourcingnet" element={<SourcingNet />} />
          <Route path="/qualityvision" element={<QualityVision />} />
          <Route path="/shopfloorai" element={<ShopFloorAI />} />
          <Route path="/alertbrain" element={<AlertBrain />} />
        </Routes>
      </main>
    </div>
  );
}
