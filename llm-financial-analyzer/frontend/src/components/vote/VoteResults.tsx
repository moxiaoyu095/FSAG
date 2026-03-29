import { useState, useEffect } from "react";
import { getVotes } from "../../api/voteApi";

const C = { surface:"#181825",card:"#313244",border:"#45475a",text:"#cdd6f4",sub:"#6c7086",blue:"#89b4fa",green:"#a6e3a1",yellow:"#f9e2af",red:"#f38ba8" };

interface VoteData { symbol: string; average: number; count: number; distribution: number[]; }

function barColor(avg: number) { return avg >= 0.7 ? C.green : avg >= 0.5 ? C.yellow : C.red; }

export default function VoteResults({ symbol }: { symbol: string }) {
  const [data, setData] = useState<VoteData | null>(null);

  useEffect(() => {
    getVotes(symbol).then(setData).catch(() => {});
  }, [symbol]);

  if (!data || data.count === 0) return null;

  const pct = Math.round(data.average * 100);
  const c = barColor(data.average);
  return (
    <div style={{ background:C.surface,border:`1px solid ${C.border}`,borderRadius:10,padding:20,marginTop:16 }}>
      <div style={{ color:C.yellow,fontWeight:700,marginBottom:12 }}>Community Votes ({data.count})</div>
      <div style={{ display:"flex",alignItems:"center",gap:12 }}>
        <div style={{ flex:1,background:C.card,borderRadius:6,height:16,overflow:"hidden" }}>
          <div style={{ width:`${pct}%`,background:c,height:"100%" }} />
        </div>
        <span style={{ color:c,fontWeight:700,minWidth:40 }}>{pct}%</span>
      </div>
      <div style={{ color:C.sub,fontSize:12,marginTop:6 }}>
        Average credibility: {(data.average * 10).toFixed(1)}/10
      </div>
    </div>
  );
}