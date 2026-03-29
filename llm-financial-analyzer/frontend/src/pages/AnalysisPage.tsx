import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
import { fetchAnalysis } from "../api/analysisApi";
import { setLoading, setData, setError } from "../store/analysisSlice";
import type { RootState } from "../store";
import Header from "../components/common/Header";
import SummaryCard from "../components/analysis/SummaryCard";
import AnalysisResult from "../components/analysis/AnalysisResult";
import VoteDialog from "../components/vote/VoteDialog";
import VoteResults from "../components/vote/VoteResults";

const TABS = ["Overview","Integrity","Valuation","Macro","Raw"] as const;
type Tab = typeof TABS[number];

const C = {
  bg:"#1e1e2e",surface:"#181825",card:"#313244",border:"#45475a",
  text:"#cdd6f4",sub:"#6c7086",blue:"#89b4fa",green:"#a6e3a1",
  yellow:"#f9e2af",red:"#f38ba8",orange:"#fab387",purple:"#cba6f7",
};

export default function AnalysisPage() {
  const { symbol } = useParams<{ symbol: string }>();
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { data, loading, error } = useSelector((s: RootState) => s.analysis);
  const [tab, setTab] = useState<Tab>("Overview");
  const [showVote, setShowVote] = useState(false);

  useEffect(() => {
    if (!symbol) return;
    if (data?.symbol === symbol) return;
    (async () => {
      dispatch(setLoading(true));
      try {
        const r = await fetchAnalysis(symbol);
        dispatch(setData(r));
      } catch (e: unknown) {
        const msg = (e as { response?: { data?: { detail?: string } }; message?: string })?.response?.data?.detail || (e as { message?: string })?.message || "Failed";
        dispatch(setError(msg));
      }
    })();
  }, [symbol]);

  return (
    <div style={{ minHeight: "100vh", background: C.bg }}>
      <Header />
      <div style={{ maxWidth: 1100, margin: "0 auto", padding: "24px 24px" }}>
        <button onClick={() => navigate("/")}
          style={{ background: "none", border: `1px solid ${C.border}`, borderRadius: 6, color: C.sub, padding: "4px 12px", cursor: "pointer", marginBottom: 16 }}>
           Back
        </button>

        {loading && <div style={{ color: C.blue, textAlign: "center", padding: 60 }}>Analyzing {symbol}...</div>}
        {error && <div style={{ color: C.red, background: "#3b1a1a", borderRadius: 8, padding: 20 }}>{error}</div>}

        {data && data.symbol === symbol && (
          <>
            <SummaryCard data={data} onVote={() => setShowVote(true)} />

            {/* Tab bar */}
            <div style={{ display: "flex", gap: 4, marginTop: 24, marginBottom: 16 }}>
              {TABS.map(t => (
                <button key={t} onClick={() => setTab(t)}
                  style={{
                    background: tab === t ? C.blue : C.card,
                    color: tab === t ? "#1e1e2e" : C.sub,
                    border: "none", borderRadius: 6, padding: "6px 18px",
                    cursor: "pointer", fontWeight: tab === t ? 700 : 400,
                  }}>
                  {t}
                </button>
              ))}
            </div>

            <AnalysisResult data={data} tab={tab} />
            <VoteResults symbol={symbol!} />

            {showVote && <VoteDialog symbol={symbol!} onClose={() => setShowVote(false)} />}
          </>
        )}
      </div>
    </div>
  );
}