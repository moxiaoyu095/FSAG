import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useSelector } from "react-redux";
import type { RootState } from "../store";

const C = {
  bg: "#1e1e2e", surface: "#181825", card: "#313244", border: "#45475a",
  text: "#cdd6f4", sub: "#6c7086", blue: "#89b4fa", green: "#a6e3a1",
  red: "#f38ba8", yellow: "#f9e2af", purple: "#cba6f7", orange: "#fab387", cyan: "#74c7ec",
};

const FEATURES = [
  { icon: "📊", title: "Benford's Law", desc: "First-digit distribution analysis for fraud detection", color: C.blue },
  { icon: "💰", title: "Multi-Valuation", desc: "DCF, P/E, P/B, Graham, PEG, NCAV and more", color: C.green },
  { icon: "🎯", title: "Investability Score", desc: "Quantified 0-100 investment viability rating", color: C.purple },
  { icon: "⚠", title: "Risk Normalization", desc: "Financial risks normalized to 0-1 scale", color: C.red },
  { icon: "📈", title: "Derivatives Arbitrage", desc: "Options pricing, Greeks, put-call parity arbitrage", color: C.cyan },
  { icon: "🌦", title: "Weather Correlation", desc: "Weather impact on commodity prices", color: C.orange },
  { icon: "🤖", title: "7 LLM Providers", desc: "OpenAI, Claude, Gemini, Qwen, DeepSeek, Zhipu, ERNIE", color: C.yellow },
  { icon: "🔍", title: "Intrinsic Value", desc: "Fair value vs market price with upside calculation", color: C.green },
];

const EXAMPLE_SYMBOLS = [
  { symbol: "AAPL", label: "Apple Inc." },
  { symbol: "MSFT", label: "Microsoft" },
  { symbol: "GOOGL", label: "Alphabet" },
  { symbol: "NVDA", label: "NVIDIA" },
  { symbol: "TSLA", label: "Tesla" },
  { symbol: "^GSPC", label: "S&P 500" },
  { symbol: "CL=F", label: "Crude Oil" },
  { symbol: "GC=F", label: "Gold" },
];

export default function DashboardPage() {
  const [input, setInput] = useState("");
  const navigate = useNavigate();
  const history = useSelector((s: RootState) => s.analysis.history);

  const go = (sym: string) => {
    if (!sym.trim()) return;
    navigate(`/analysis/${sym.trim().toUpperCase()}`);
  };

  return (
    <div style={{ padding: "40px 32px", maxWidth: 1000, margin: "0 auto" }}>
      {/* Hero */}
      <div style={{ textAlign: "center", marginBottom: 40 }}>
        <h1 style={{ color: C.blue, fontSize: 32, fontWeight: 900, margin: 0 }}>FSAG Financial Analyzer</h1>
        <p style={{ color: C.sub, fontSize: 14, marginTop: 8 }}>
          Comprehensive financial analysis with Benford's Law fraud detection, multi-model valuation,
          investability scoring, derivatives arbitrage, and weather-commodity correlation.
        </p>
      </div>

      {/* Search */}
      <form onSubmit={e => { e.preventDefault(); go(input); }} style={{
        display: "flex", gap: 12, marginBottom: 32, maxWidth: 600, margin: "0 auto 32px",
      }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Enter symbol (AAPL, ^GSPC, CL=F, BTC-USD...)"
          style={{
            flex: 1, padding: "12px 20px", borderRadius: 10,
            border: `1px solid ${C.border}`, background: C.surface,
            color: C.text, fontSize: 15, outline: "none",
          }}
        />
        <button type="submit" style={{
          padding: "12px 28px", borderRadius: 10, border: "none",
          background: C.blue, color: C.bg, fontWeight: 700, cursor: "pointer", fontSize: 15,
        }}>
          Analyze
        </button>
      </form>

      {/* Quick Access */}
      <div style={{ marginBottom: 32 }}>
        <h3 style={{ color: C.sub, fontSize: 12, textTransform: "uppercase", letterSpacing: 1, marginBottom: 12 }}>
          Quick Access
        </h3>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {EXAMPLE_SYMBOLS.map(e => (
            <button key={e.symbol} onClick={() => go(e.symbol)} style={{
              padding: "6px 14px", borderRadius: 6, border: `1px solid ${C.border}`,
              background: C.surface, color: C.text, cursor: "pointer", fontSize: 12,
            }}>
              <span style={{ fontWeight: 700 }}>{e.symbol}</span>
              <span style={{ color: C.sub, marginLeft: 6 }}>{e.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* History */}
      {history.length > 0 && (
        <div style={{ marginBottom: 32 }}>
          <h3 style={{ color: C.sub, fontSize: 12, textTransform: "uppercase", letterSpacing: 1, marginBottom: 12 }}>
            Recent Searches
          </h3>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {history.map(s => (
              <button key={s} onClick={() => go(s)} style={{
                padding: "4px 12px", borderRadius: 6, border: `1px solid ${C.blue}`,
                background: "transparent", color: C.blue, cursor: "pointer", fontSize: 12, fontWeight: 600,
              }}>
                {s}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Features */}
      <h3 style={{ color: C.sub, fontSize: 12, textTransform: "uppercase", letterSpacing: 1, marginBottom: 12 }}>
        Platform Features
      </h3>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12 }}>
        {FEATURES.map(f => (
          <div key={f.title} style={{
            background: C.surface, border: `1px solid ${C.border}`, borderRadius: 10,
            padding: 16, textAlign: "center",
          }}>
            <div style={{ fontSize: 24, marginBottom: 8 }}>{f.icon}</div>
            <div style={{ color: f.color, fontWeight: 700, fontSize: 13, marginBottom: 4 }}>{f.title}</div>
            <div style={{ color: C.sub, fontSize: 11 }}>{f.desc}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
