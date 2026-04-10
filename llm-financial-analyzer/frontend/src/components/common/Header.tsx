import { Link, useLocation } from "react-router-dom";

const C = { bg: "#181825", border: "#45475a", text: "#cdd6f4", blue: "#89b4fa", sub: "#6c7086" };

export default function Header() {
  const loc = useLocation();
  const links = [
    { to: "/", label: "Dashboard" },
    { to: "/prompt", label: "Prompts" },
  ];
  return (
    <div style={{ background: C.bg, borderBottom: `1px solid ${C.border}`, padding: "0 24px", display: "flex", alignItems: "center", height: 52 }}>
      <span style={{ color: C.blue, fontWeight: 800, fontSize: 16, marginRight: 32 }}>FSAG Financial Analyzer</span>
      {links.map(l => (
        <Link key={l.to} to={l.to}
          style={{ color: loc.pathname === l.to ? C.blue : C.sub, marginRight: 20, textDecoration: "none", fontSize: 14, fontWeight: loc.pathname === l.to ? 700 : 400 }}>
          {l.label}
        </Link>
      ))}
    </div>
  );
}
