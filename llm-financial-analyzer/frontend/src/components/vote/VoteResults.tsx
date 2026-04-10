import { useEffect, useState } from "react";
import { getVotes } from "../../api/voteApi";
import type { VoteData } from "../../types";

const C = {
  surface: "#181825", card: "#313244", border: "#45475a",
  text: "#cdd6f4", sub: "#6c7086", blue: "#89b4fa", green: "#a6e3a1",
  yellow: "#f9e2af", red: "#f38ba8",
};

export default function VoteResults({ symbol }: { symbol: string }) {
  const [data, setData] = useState<VoteData | null>(null);

  useEffect(() => {
    getVotes(symbol).then(setData).catch(() => {});
  }, [symbol]);

  if (!data) return null;

  const avg = data.average;
  const color = avg == null ? C.sub : avg >= 0.7 ? C.green : avg >= 0.5 ? C.yellow : C.red;

  return (
    <div style={{
      background: C.surface, border: `1px solid ${C.border}`, borderRadius: 10,
      padding: 16, marginTop: 12,
    }}>
      <div style={{ color: C.blue, fontWeight: 700, fontSize: 14, marginBottom: 8 }}>
        Community Votes - {symbol}
      </div>
      <div style={{ display: "flex", gap: 24 }}>
        <div>
          <span style={{ color: C.sub, fontSize: 12 }}>Total Votes </span>
          <span style={{ color: C.text, fontWeight: 700 }}>{data.count}</span>
        </div>
        <div>
          <span style={{ color: C.sub, fontSize: 12 }}>Average Score </span>
          <span style={{ color, fontWeight: 700 }}>
            {avg != null ? `${(avg * 10).toFixed(1)}/10` : "N/A"}
          </span>
        </div>
      </div>
      {data.votes.length > 0 && (
        <div style={{ marginTop: 8, display: "flex", gap: 4, flexWrap: "wrap" }}>
          {data.votes.map((v, i) => (
            <span key={i} style={{
              background: C.card, borderRadius: 4, padding: "2px 6px",
              color: v >= 0.7 ? C.green : v >= 0.5 ? C.yellow : C.red,
              fontSize: 11,
            }}>
              {(v * 10).toFixed(0)}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
