const C = {
  surface:"#181825",card:"#313244",border:"#45475a",text:"#cdd6f4",
  sub:"#6c7086",blue:"#89b4fa",green:"#a6e3a1",yellow:"#f9e2af",red:"#f38ba8",
};

function grade(score: number) {
  if (score >= 80) return { g:"A", c: C.green };
  if (score >= 65) return { g:"B", c: C.blue };
  if (score >= 50) return { g:"C", c: C.yellow };
  if (score >= 35) return { g:"D", c: "#fab387" };
  return { g:"F", c: C.red };
}

export default function SummaryCard({ data, onVote }: { data: Record<string, unknown>; onVote: () => void }) {
  const score = typeof data.integrity_score === "number" ? data.integrity_score : 0;
  const { g, c } = grade(score);
  const price = data.price as number | undefined;
  const change = data.change_pct as number | undefined;
  return (
    <div style={{ background: C.surface, border:`1px solid ${C.border}`, borderRadius:12, padding:24 }}>
      <div style={{ display:"flex", justifyContent:"space-between", alignItems:"flex-start" }}>
        <div>
          <div style={{ color:C.blue, fontSize:22, fontWeight:800 }}>{data.symbol as string}</div>
          <div style={{ color:C.sub, fontSize:13 }}>{data.company as string}</div>
          {price != null && (
            <div style={{ marginTop:8 }}>
              <span style={{ color:C.text, fontSize:20, fontWeight:700 }}>${price.toFixed(2)}</span>
              {change != null && (
                <span style={{ marginLeft:10, color: change >= 0 ? C.green : C.red, fontSize:14 }}>
                  {change >= 0 ? "+" : ""}{change.toFixed(2)}%
                </span>
              )}
            </div>
          )}
        </div>
        <div style={{ textAlign:"center" }}>
          <div style={{ width:64, height:64, borderRadius:"50%", border:`3px solid ${c}`, display:"flex", alignItems:"center", justifyContent:"center", background:C.card }}>
            <span style={{ color:c, fontSize:26, fontWeight:900 }}>{g}</span>
          </div>
          <div style={{ color:C.sub, fontSize:11, marginTop:4 }}>Integrity</div>
          <div style={{ color:c, fontWeight:700 }}>{score.toFixed(0)}/100</div>
        </div>
      </div>
      <button onClick={onVote}
        style={{ marginTop:16, background:C.card, border:`1px solid ${C.border}`, borderRadius:8, color:C.yellow, padding:"6px 16px", cursor:"pointer" }}>
        Vote on Credibility
      </button>
    </div>
  );
}