import type {
  SymbolAnalysis,
  Investability,
  MarketData,
  Snapshot,
  AnalysisMeta,
  AnalysisScores,
} from "../../types";

const C = {
  surface: "var(--surface)",
  border: "var(--line)",
  text: "var(--text)",
  muted: "var(--muted)",
  teal: "var(--teal)",
  gold: "var(--gold)",
  green: "var(--green)",
  red: "var(--red)",
};

function scoreTone(score: number) {
  if (score >= 75) return C.green;
  if (score >= 55) return C.gold;
  return C.red;
}

function fmtPrice(value?: number | null, currency?: string) {
  if (typeof value !== "number") return "N/A";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: currency || "USD",
    maximumFractionDigits: 2,
  }).format(value);
}

export default function SummaryCard({ data }: { data: SymbolAnalysis }) {
  const investability: Investability = data.investability;
  const market: MarketData = data.market;
  const snapshot: Snapshot = data.snapshot;
  const meta: AnalysisMeta = data.meta ?? {};
  const scores: AnalysisScores = data.scores;
  const score = typeof investability.score === "number" ? investability.score : 0;
  const tone = scoreTone(score);

  return (
    <section
      style={{
        background: "linear-gradient(135deg, rgba(100,149,237,0.15), rgba(173,216,230,0.05))",
        border: `1px solid ${C.border}`,
        borderRadius: 26,
        padding: 24,
        boxShadow: "0 20px 60px rgba(0,0,0,0.15)",
      }}
    >
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1.25fr 0.75fr",
          gap: 18,
          alignItems: "center",
        }}
      >
        <div>
          <div style={{ color: C.gold, fontSize: 12, letterSpacing: "0.18em", textTransform: "uppercase" }}>
            {data.asset_class} / {data.quote_type}
          </div>
          <div style={{ marginTop: 8, display: "flex", flexWrap: "wrap", alignItems: "baseline", gap: 10 }}>
            <h1 style={{ margin: 0, fontSize: 34 }}>{data.symbol}</h1>
            <span style={{ color: C.muted, fontSize: 16 }}>{data.name}</span>
          </div>
          <div style={{ marginTop: 16, display: "flex", flexWrap: "wrap", gap: 18, alignItems: "center" }}>
            <div style={{ fontSize: 26, fontWeight: 700 }}>
              {fmtPrice(market.current, market.currency)}
            </div>
            {typeof market.change_pct === "number" && (
              <div style={{ color: market.change_pct >= 0 ? C.green : C.red, fontWeight: 700 }}>
                {market.change_pct >= 0 ? "+" : ""}
                {market.change_pct.toFixed(2)}%
              </div>
            )}
            <div style={{ color: C.muted }}>
              {snapshot.sector || "Unknown sector"}
              {snapshot.country ? ` / ${snapshot.country}` : ""}
            </div>
            {meta.data_source === "demo_fallback" && (
              <div
                style={{
                  color: C.gold,
                  border: `1px solid ${C.border}`,
                  borderRadius: 999,
                  padding: "6px 10px",
                  fontSize: 12,
                  background: "rgba(243,191,104,0.08)",
                }}
              >
                {meta.demo_mode ? "Presentation demo data" : "Demo fallback data"}
              </div>
            )}
          </div>
          <div
            style={{
              marginTop: 18,
              padding: 16,
              borderRadius: 18,
              border: `1px solid ${C.border}`,
              background: "rgba(173,216,230,0.15)",
              color: C.text,
              lineHeight: 1.7,
            }}
          >
            {investability.thesis || "No summary available."}
          </div>
          {meta.data_source === "demo_fallback" && (
            <div
              style={{
                marginTop: 12,
                padding: 14,
                borderRadius: 16,
                border: "1px solid rgba(243,191,104,0.35)",
                background: "rgba(243,191,104,0.08)",
                color: C.gold,
                lineHeight: 1.7,
                fontSize: 13,
              }}
            >
              {meta.demo_mode
                ? "Synthetic demo data. This is generated presentation content, not real market, statement, or valuation data."
                : "Demo fallback data. Live upstream data was unavailable, so this response is not suitable for real analysis."}
            </div>
          )}
          {typeof meta.reason === "string" && meta.reason ? (
            <div style={{ marginTop: 10, color: C.muted, fontSize: 12, lineHeight: 1.6 }}>{meta.reason}</div>
          ) : null}
        </div>

        <div
          style={{
            justifySelf: "stretch",
            background: "rgba(173,216,230,0.2)",
            border: `1px solid ${C.border}`,
            borderRadius: 24,
            padding: 20,
          }}
        >
          <div style={{ display: "flex", justifyContent: "center" }}>
            <div
              style={{
                width: 128,
                height: 128,
                borderRadius: "50%",
                border: `5px solid ${tone}`,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                background: "rgba(173,216,230,0.3)",
                boxShadow: `0 0 40px ${tone}22`,
              }}
            >
              <div style={{ color: tone, fontSize: 36, fontWeight: 800 }}>{score.toFixed(0)}</div>
              <div style={{ color: C.muted, fontSize: 12 }}>Investability</div>
            </div>
          </div>
          <div style={{ marginTop: 16, color: tone, fontWeight: 700, fontSize: 18, textAlign: "center" }}>
            {investability.rating || "Unrated"}
          </div>
          <div style={{ marginTop: 14, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
            {[
              ["Valuation", data.scores?.valuation],
              ["Quality", data.scores?.quality],
              ["Safety", data.scores?.financial_safety],
              ["Confidence", data.scores?.confidence],
            ].map(([label, value]) => (
              <div
                key={label}
                style={{
                  borderRadius: 14,
                  padding: "12px 14px",
                  border: `1px solid ${C.border}`,
                  background: "rgba(173,216,230,0.25)",
                }}
              >
                <div style={{ color: C.muted, fontSize: 12 }}>{label}</div>
                <div style={{ color: C.text, fontWeight: 700, marginTop: 4 }}>
                  {typeof value === "number" ? value.toFixed(0) : "N/A"}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
