import { useState, useCallback, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useSelector, useDispatch } from "react-redux";
import type { RootState, AppDispatch } from "../store";
import { setLoading, setData, setDerivatives, setWeather, setError, clear } from "../store/analysisSlice";
import { fetchAnalysis, fetchDerivatives, fetchWeather } from "../api/analysisApi";
import SummaryCard from "../components/analysis/SummaryCard";
import AnalysisResult from "../components/analysis/AnalysisResult";
import VoteDialog from "../components/vote/VoteDialog";

const C = {
  bg: "#1e1e2e", surface: "#181825", card: "#313244", border: "#45475a",
  text: "#cdd6f4", sub: "#6c7086", blue: "#89b4fa", green: "#a6e3a1",
  red: "#f38ba8", yellow: "#f9e2af", purple: "#cba6f7", orange: "#fab387", cyan: "#74c7ec",
};

const TABS = ["Overview", "Integrity", "Valuation", "Investability", "Macro", "Derivatives", "Weather", "Raw"] as const;

export default function AnalysisPage() {
  const { symbol: paramSymbol } = useParams<{ symbol: string }>();
  const navigate = useNavigate();
  const dispatch = useDispatch<AppDispatch>();
  const { data, derivatives, weather, loading, error } = useSelector((s: RootState) => s.analysis);

  const [input, setInput] = useState(paramSymbol || "");
  const [tab, setTab] = useState<string>("Overview");
  const [showVote, setShowVote] = useState(false);

  const doAnalyze = useCallback(async (sym: string) => {
    if (!sym.trim()) return;
    dispatch(clear());
    dispatch(setLoading(true));
    try {
      const result = await fetchAnalysis(sym.trim());
      dispatch(setData(result));
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Analysis failed";
      dispatch(setError(msg));
    }
  }, [dispatch]);

  useEffect(() => {
    if (paramSymbol && paramSymbol !== data?.symbol) {
      setInput(paramSymbol);
      doAnalyze(paramSymbol);
    }
  }, [paramSymbol, data?.symbol, doAnalyze]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const s = input.trim().toUpperCase();
    if (!s) return;
    navigate(`/analysis/${s}`);
    doAnalyze(s);
  };

  const loadDerivatives = async () => {
    if (!data?.symbol) return;
    try {
      const d = await fetchDerivatives(data.symbol);
      dispatch(setDerivatives(d));
    } catch { /* ignore */ }
  };

  const loadWeather = async () => {
    if (!data?.symbol) return;
    try {
      const w = await fetchWeather(data.symbol);
      dispatch(setWeather(w));
    } catch { /* ignore */ }
  };

  return (
    <div style={{ padding: "24px 32px", maxWidth: 1200, margin: "0 auto" }}>
      {/* Search */}
      <form onSubmit={handleSubmit} style={{ display: "flex", gap: 12, marginBottom: 24 }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Enter symbol (e.g. AAPL, MSFT, ^GSPC, CL=F)"
          style={{
            flex: 1, padding: "10px 16px", borderRadius: 8,
            border: `1px solid ${C.border}`, background: C.surface,
            color: C.text, fontSize: 14, outline: "none",
          }}
        />
        <button type="submit" disabled={loading} style={{
          padding: "10px 24px", borderRadius: 8, border: "none",
          background: loading ? C.sub : C.blue, color: C.bg,
          fontWeight: 700, cursor: loading ? "wait" : "pointer", fontSize: 14,
        }}>
          {loading ? "Analyzing..." : "Analyze"}
        </button>
      </form>

      {/* Error */}
      {error && (
        <div style={{ background: "#45141a", border: `1px solid ${C.red}`, borderRadius: 8, padding: "12px 16px", color: C.red, marginBottom: 16 }}>
          {error}
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div style={{ textAlign: "center", padding: 60, color: C.sub }}>
          <div style={{ fontSize: 24, marginBottom: 8 }}>Loading analysis...</div>
          <div>Fetching market data, computing Benford's Law, valuations, risk scores...</div>
        </div>
      )}

      {/* Results */}
      {data && !loading && (
        <>
          <SummaryCard data={data} onVote={() => setShowVote(true)} />

          {/* Tabs */}
          <div style={{ display: "flex", gap: 4, marginBottom: 16, flexWrap: "wrap" }}>
            {TABS.map(t => (
              <button key={t} onClick={() => {
                setTab(t);
                if (t === "Derivatives" && !derivatives) loadDerivatives();
                if (t === "Weather" && !weather) loadWeather();
              }} style={{
                padding: "8px 16px", borderRadius: 6, border: "none",
                background: tab === t ? C.blue : C.card, color: tab === t ? C.bg : C.text,
                fontWeight: tab === t ? 700 : 400, cursor: "pointer", fontSize: 13,
              }}>
                {t}
              </button>
            ))}
            <button onClick={() => setShowVote(true)} style={{
              padding: "8px 16px", borderRadius: 6, border: `1px solid ${C.purple}`,
              background: "transparent", color: C.purple, fontWeight: 600, cursor: "pointer",
              marginLeft: "auto", fontSize: 13,
            }}>
              Vote
            </button>
          </div>

          {/* Tab load buttons */}
          {tab === "Derivatives" && !derivatives && (
            <button onClick={loadDerivatives} style={{
              padding: "8px 20px", borderRadius: 6, border: "none",
              background: C.cyan, color: C.bg, fontWeight: 700, cursor: "pointer", marginBottom: 16,
            }}>
              Load Derivatives Analysis
            </button>
          )}
          {tab === "Weather" && !weather && (
            <button onClick={loadWeather} style={{
              padding: "8px 20px", borderRadius: 6, border: "none",
              background: C.orange, color: C.bg, fontWeight: 700, cursor: "pointer", marginBottom: 16,
            }}>
              Load Weather-Commodity Analysis
            </button>
          )}

          <AnalysisResult data={data} tab={tab} derivatives={derivatives} weather={weather} />

          {showVote && <VoteDialog symbol={data.symbol} onClose={() => setShowVote(false)} />}
        </>
      )}
    </div>
  );
}
