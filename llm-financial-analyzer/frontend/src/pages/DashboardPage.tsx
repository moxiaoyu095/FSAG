import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
import { fetchAnalysis } from "../api/analysisApi";
import { setLoading, setData, setError } from "../store/analysisSlice";
import type { RootState } from "../store";
import Header from "../components/common/Header";

const QUICK = ["AAPL","TSLA","BTC-USD","GC=F","SPY","EURUSD=X","^SPX","0700.HK","600519.SS","CL=F"];

const C = {
  bg: "#1e1e2e", surface: "#181825", card: "#313244",
  border: "#45475a", text: "#cdd6f4", sub: "#6c7086",
  blue: "#89b4fa", green: "#a6e3a1", yellow: "#f9e2af",
  red: "#f38ba8", orange: "#fab387", purple: "#cba6f7",
};

export default function DashboardPage() {
  const [input, setInput] = useState("");
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { loading, error, history } = useSelector((s: RootState) => s.analysis);

  const run = async (sym: string) => {
    if (!sym.trim()) return;
    const s = sym.trim().toUpperCase();
    dispatch(setLoading(true));
    try {
      const data = await fetchAnalysis(s);
      dispatch(setData(data));
      navigate(`/analysis/${s}`);
    } catch (e: unknown) {
      const msg = (e as { response?: { data?: { detail?: string } }; message?: string })?.response?.data?.detail || (e as { message?: string })?.message || "Query failed";
      dispatch(setError(msg));
    }
  };

  return (
    <div style={{ minHeight: "100vh", background: C.bg }}>
      <Header />
      <div style={{ maxWidth: 900, margin: "0 auto", padding: "32px 24px" }}>

        {/* Search card */}
        <div style={{ background: C.surface, borderRadius: 12, padding: 32, border: `1px solid ${C.border}`, marginBottom: 24 }}>
          <h2 style={{ color: C.blue, marginBottom: 8, fontSize: 20 }}>Asset Query</h2>
          <p style={{ color: C.sub, marginBottom: 20, fontSize: 13 }}>
            Stocks (AAPL)  Futures (GC=F)  Crypto (BTC-USD)  Forex (EURUSD=X)  ETF (SPY)  Index (^SPX)
          </p>
          <div style={{ display: "flex", gap: 12 }}>
            <input
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === "Enter" && run(input)}
              placeholder="Enter ticker symbol..."
              style={{
                flex: 1, background: C.card, border: `1px solid ${C.border}`,
                borderRadius: 8, color: C.text, padding: "10px 16px", fontSize: 15,
                outline: "none",
              }}
            />
            <button
              onClick={() => run(input)}
              disabled={loading}
              style={{
                background: loading ? C.card : C.blue, color: "#1e1e2e",
                border: "none", borderRadius: 8, padding: "10px 24px",
                fontWeight: 700, cursor: loading ? "wait" : "pointer", fontSize: 14,
              }}
            >
              {loading ? "Loading..." : "Analyze"}
            </button>
          </div>

          {/* Quick buttons */}
          <div style={{ marginTop: 16, display: "flex", gap: 8, flexWrap: "wrap" }}>
            <span style={{ color: C.sub, lineHeight: "26px" }}>Quick:</span>
            {QUICK.map(s => (
              <button key={s} onClick={() => { setInput(s); run(s); }}
                style={{
                  background: C.card, border: `1px solid ${C.border}`, borderRadius: 6,
                  color: C.blue, padding: "2px 10px", cursor: "pointer", fontSize: 12,
                }}>
                {s}
              </button>
            ))}
          </div>

          {error && (
            <div style={{ marginTop: 16, background: "#3b1a1a", border: `1px solid ${C.red}`, borderRadius: 8, padding: "12px 16px", color: C.red }}>
              {error}
            </div>
          )}
        </div>

        {/* History */}
        {history.length > 0 && (
          <div style={{ background: C.surface, borderRadius: 12, padding: 24, border: `1px solid ${C.border}` }}>
            <h3 style={{ color: C.yellow, marginBottom: 16 }}>Recent Queries</h3>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {history.map(s => (
                <button key={s} onClick={() => run(s)}
                  style={{
                    background: C.card, border: `1px solid ${C.border}`, borderRadius: 8,
                    color: C.text, padding: "6px 16px", cursor: "pointer", fontSize: 13,
                  }}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Feature cards */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(200px,1fr))", gap: 16, marginTop: 24 }}>
          {[
            { icon: "", title: "Benford Analysis", desc: "Statistical fraud detection via leading-digit distribution", color: C.blue },
            { icon: "", title: "Cash Flow Quality", desc: "OCF quality, receivables, inventory, leverage signals", color: C.green },
            { icon: "", title: "Compliance Check", desc: "Offshore risk, governance, exchange disclosure standards", color: C.yellow },
            { icon: "", title: "Multi-Method Valuation", desc: "DCF, P/E, P/B, EV/EBITDA, DDM with adjustable parameters", color: C.purple },
            { icon: "", title: "Macro Factors", desc: "Geopolitics, rates, FX, sector cycle impact analysis", color: C.orange },
            { icon: "", title: "Market Voting", desc: "Community-driven credibility consensus scoring", color: C.red },
          ].map(c => (
            <div key={c.title} style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 10, padding: 20 }}>
              <div style={{ fontSize: 28, marginBottom: 8 }}>{c.icon}</div>
              <div style={{ color: c.color, fontWeight: 700, marginBottom: 6 }}>{c.title}</div>
              <div style={{ color: C.sub, fontSize: 12 }}>{c.desc}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}