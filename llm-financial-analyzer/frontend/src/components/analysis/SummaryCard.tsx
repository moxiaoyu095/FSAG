import type { AnalysisResponse } from "../../types";

const C = {
  surface: "#181825", card: "#313244", border: "#45475a", text: "#cdd6f4",
  sub: "#6c7086", blue: "#89b4fa", green: "#a6e3a1", yellow: "#f9e2af", red: "#f38ba8",
  purple: "#cba6f7", orange: "#fab387",
};

function grade(score: number) {
  if (score >= 80) return { g: "A", c: C.green };
  if (score >= 65) return { g: "B", c: C.blue };
  if (score >= 50) return { g: "C", c: C.yellow };
  if (score >= 35) return { g: "D", c: C.orange };
  return { g: "F", c: C.red };
}

export default function SummaryCard({ data, onVote }: { data: AnalysisResponse; onVote: () => void }) {
  const intScore = data.integrity?.total?.score ?? 0;
  const invScore = data.investability?.score ?? 0;
  const { g, c } = grade(intScore);
  const price = data.price?.current;
  const changePct = data.price?.change_pct;
  const upside = data.investability?.intrinsic_value?.upside_pct;

  return (
    <div style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 12, padding: 24 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        {/* Left: symbol/price info */}
        <div>
          <div style={{ color: C.blue, fontSize: 22, fontWeight: 800 }}>{data.symbol}</div>
          <div style={{ color: C.sub, fontSize: 13 }}>{data.company?.name || data.name}</div>
          <div style={{ color: C.sub, fontSize: 12 }}>
            {data.company?.sector} · {data.company?.exchange} · {data.quote_type}
          </div>
          {price != null && (
            <div style={{ marginTop: 8 }}>
              <span style={{ color: C.text, fontSize: 20, fontWeight: 700 }}>
                {data.price?.currency === "USD" ? "$" : ""}{price.toFixed(2)}
              </span>
              {changePct != null && (
                <span style={{ marginLeft: 10, color: changePct >= 0 ? C.green : C.red, fontSize: 14 }}>
                  {changePct >= 0 ? "+" : ""}{changePct.toFixed(2)}%
                </span>
              )}
            </div>
          )}
          {upside != null && (
            <div style={{ marginTop: 4, fontSize: 12, color: upside > 0 ? C.green : C.red }}>
              Intrinsic Value Upside: {upside > 0 ? "+" : ""}{upside.toFixed(1)}% · {data.investability?.intrinsic_value?.verdict}
            </div>
          )}
        </div>

        {/* Right: scores */}
        <div style={{ display: "flex", gap: 16, alignItems: "center" }}>
          {/* Integrity badge */}
          <div style={{ textAlign: "center" }}>
            <div style={{ width: 58, height: 58, borderRadius: "50%", border: `3px solid ${c}`, display: "flex", alignItems: "center", justifyContent: "center", background: C.card }}>
              <span style={{ color: c, fontSize: 24, fontWeight: 900 }}>{g}</span>
            </div>
            <div style={{ color: C.sub, fontSize: 10, marginTop: 4 }}>Integrity</div>
            <div style={{ color: c, fontWeight: 700, fontSize: 12 }}>{intScore.toFixed(0)}/100</div>
          </div>

          {/* Investability badge */}
          <div style={{ textAlign: "center" }}>
            <div style={{
              width: 58, height: 58, borderRadius: "50%",
              border: `3px solid ${grade(invScore).c}`,
              display: "flex", alignItems: "center", justifyContent: "center", background: C.card,
            }}>
              <span style={{ color: grade(invScore).c, fontSize: 18, fontWeight: 900 }}>
                {invScore.toFixed(0)}
              </span>
            </div>
            <div style={{ color: C.sub, fontSize: 10, marginTop: 4 }}>Investability</div>
            <div style={{ color: grade(invScore).c, fontWeight: 700, fontSize: 12 }}>
              {data.investability?.grade}
            </div>
          </div>
        </div>
      </div>

      <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
        <button onClick={onVote}
          style={{ background: C.card, border: `1px solid ${C.border}`, borderRadius: 8, color: C.yellow, padding: "6px 16px", cursor: "pointer", fontSize: 12 }}>
          Vote on Credibility
        </button>
        <span style={{ color: C.sub, fontSize: 12, lineHeight: "30px" }}>
          {data.investability?.recommendation}
        </span>
      </div>
    </div>
  );
}
