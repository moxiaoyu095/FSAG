import { useState } from "react";
import { submitVote } from "../../api/voteApi";

const C = { bg:"#1e1e2e",surface:"#181825",card:"#313244",border:"#45475a",text:"#cdd6f4",sub:"#6c7086",blue:"#89b4fa",green:"#a6e3a1",yellow:"#f9e2af",red:"#f38ba8" };

export default function VoteDialog({ symbol, onClose }: { symbol: string; onClose: () => void }) {
  const [score, setScore] = useState(7);
  const [submitted, setSubmitted] = useState(false);
  const [err, setErr] = useState("");

  const submit = async () => {
    try {
      await submitVote(symbol, score / 10);
      setSubmitted(true);
      setTimeout(onClose, 1200);
    } catch { setErr("Submit failed"); }
  };

  return (
    <div style={{ position:"fixed",inset:0,background:"rgba(0,0,0,0.7)",display:"flex",alignItems:"center",justifyContent:"center",zIndex:1000 }} onClick={onClose}>
      <div style={{ background:C.surface,border:`1px solid ${C.border}`,borderRadius:12,padding:32,minWidth:340 }} onClick={e=>e.stopPropagation()}>
        <div style={{ color:C.blue,fontWeight:700,fontSize:16,marginBottom:4 }}>Vote on {symbol}</div>
        <div style={{ color:C.sub,fontSize:12,marginBottom:20 }}>Rate the credibility of this asset's financials (110)</div>
        {submitted ? (
          <div style={{ color:C.green,textAlign:"center",fontSize:18 }}>Submitted!</div>
        ) : <>
          <div style={{ display:"flex",alignItems:"center",gap:12,marginBottom:20 }}>
            <input type="range" min={1} max={10} value={score} onChange={e=>setScore(+e.target.value)} style={{ flex:1 }} />
            <div style={{ background:C.card,border:`1px solid ${C.border}`,borderRadius:6,padding:"4px 12px",color:C.yellow,fontWeight:700,minWidth:36,textAlign:"center" }}>{score}</div>
          </div>
          {err && <div style={{ color:C.red,marginBottom:8 }}>{err}</div>}
          <div style={{ display:"flex",gap:8 }}>
            <button onClick={submit} style={{ flex:1,background:C.blue,border:"none",borderRadius:6,color:"#1e1e2e",padding:"8px",fontWeight:700,cursor:"pointer" }}>Submit</button>
            <button onClick={onClose} style={{ flex:1,background:C.card,border:`1px solid ${C.border}`,borderRadius:6,color:C.sub,padding:"8px",cursor:"pointer" }}>Cancel</button>
          </div>
        </>}
      </div>
    </div>
  );
}