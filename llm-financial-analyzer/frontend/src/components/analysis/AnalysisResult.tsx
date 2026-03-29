const C = {
  surface:"#181825",card:"#313244",border:"#45475a",text:"#cdd6f4",
  sub:"#6c7086",blue:"#89b4fa",green:"#a6e3a1",yellow:"#f9e2af",
  red:"#f38ba8",orange:"#fab387",purple:"#cba6f7",
};

function Row({ label, value, color }: { label: string; value: unknown; color?: string }) {
  return (
    <div style={{ display:"flex", justifyContent:"space-between", padding:"6px 0", borderBottom:`1px solid ${C.border}` }}>
      <span style={{ color:C.sub, fontSize:13 }}>{label}</span>
      <span style={{ color: color || C.text, fontSize:13, fontWeight:600 }}>{String(value ?? "N/A")}</span>
    </div>
  );
}

function Section({ title, children, color }: { title:string; children:React.ReactNode; color?:string }) {
  return (
    <div style={{ background:C.surface, border:`1px solid ${C.border}`, borderRadius:10, padding:20, marginBottom:16 }}>
      <div style={{ color: color || C.blue, fontWeight:700, marginBottom:12 }}>{title}</div>
      {children}
    </div>
  );
}

function scoreColor(s: number) { return s >= 70 ? C.green : s >= 50 ? C.yellow : C.red; }

type D = Record<string, unknown>;

function Overview({ d }: { d: D }) {
  const fin = d.financials as D | undefined;
  return (
    <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap:16 }}>
      <Section title="Market Data" color={C.blue}>
        <Row label="Symbol" value={d.symbol} />
        <Row label="Company" value={d.company} />
        <Row label="Asset Type" value={d.asset_type} />
        <Row label="Price" value={d.price != null ? `$${(d.price as number).toFixed(2)}` : undefined} />
        <Row label="Change %" value={d.change_pct != null ? `${(d.change_pct as number).toFixed(2)}%` : undefined} color={((d.change_pct as number) || 0) >= 0 ? C.green : C.red} />
        <Row label="Volume" value={d.volume} />
        <Row label="Market Cap" value={d.market_cap} />
        <Row label="52W High" value={d.week52_high} />
        <Row label="52W Low" value={d.week52_low} />
      </Section>
      {fin && (
        <Section title="Financials" color={C.purple}>
          <Row label="Revenue" value={fin.revenue} />
          <Row label="Net Income" value={fin.net_income} />
          <Row label="P/E Ratio" value={fin.pe_ratio} />
          <Row label="EPS" value={fin.eps} />
          <Row label="ROE" value={fin.roe} />
          <Row label="Debt/Equity" value={fin.debt_equity} />
          <Row label="FCF" value={fin.fcf} />
          <Row label="OCF" value={fin.ocf} />
        </Section>
      )}
    </div>
  );
}

function Integrity({ d }: { d: D }) {
  const benford = d.benford as D | undefined;
  const fraud = d.fraud as D | undefined;
  const compliance = d.compliance as D | undefined;
  return (
    <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr 1fr", gap:16 }}>
      <Section title="Benford Analysis" color={C.blue}>
        {benford ? <>
          <Row label="Score" value={`${(benford.score as number).toFixed(1)}/100`} color={scoreColor(benford.score as number)} />
          <Row label="Chi-Square" value={(benford.chi_square as number).toFixed(3)} />
          <Row label="MAD" value={(benford.mad as number).toFixed(4)} />
          {(benford.flags as string[])?.map((f,i)=><Row key={i} label="Flag" value={f} color={C.red} />)}
        </> : <span style={{color:C.sub}}>N/A</span>}
      </Section>
      <Section title="Cash Flow Quality" color={C.orange}>
        {fraud ? <>
          <Row label="Score" value={`${(fraud.score as number).toFixed(1)}/100`} color={scoreColor(fraud.score as number)} />
          <Row label="OCF Quality" value={(fraud.ocf_quality as number).toFixed(2)} />
          <Row label="Receivables Change" value={(fraud.receivables_change as number).toFixed(2)} />
          <Row label="Inventory Change" value={fraud.inventory_change != null ? (fraud.inventory_change as number).toFixed(2) : "N/A"} />
          {(fraud.flags as string[])?.map((f,i)=><Row key={i} label="Flag" value={f} color={C.red} />)}
        </> : <span style={{color:C.sub}}>N/A</span>}
      </Section>
      <Section title="Compliance" color={C.yellow}>
        {compliance ? <>
          <Row label="Score" value={`${(compliance.score as number).toFixed(1)}/100`} color={scoreColor(compliance.score as number)} />
          <Row label="Exchange" value={compliance.exchange} />
          <Row label="Currency" value={compliance.currency} />
          {(compliance.flags as string[])?.map((f,i)=><Row key={i} label="Flag" value={f} color={C.red} />)}
        </> : <span style={{color:C.sub}}>N/A</span>}
      </Section>
    </div>
  );
}

function Valuation({ d }: { d: D }) {
  const val = d.valuation as D | undefined;
  if (!val) return <span style={{color:C.sub}}>No valuation data available.</span>;
  return (
    <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap:16 }}>
      {(Object.entries(val) as [string, D][]).map(([k, v]) => (
        <Section key={k} title={k.replace("_"," ").toUpperCase()} color={C.purple}>
          {typeof v === "object" && v !== null
            ? Object.entries(v).map(([lbl,val]) => <Row key={lbl} label={lbl} value={typeof val === "number" ? val.toFixed(2) : val} />)
            : <Row label="Value" value={v} />}
        </Section>
      ))}
    </div>
  );
}

function Macro({ d }: { d: D }) {
  const macro = d.macro_factors as D | undefined;
  if (!macro) return <span style={{color:C.sub}}>No macro data.</span>;
  return (
    <Section title="Macro Factors" color={C.orange}>
      {Object.entries(macro).map(([k, v]) => <Row key={k} label={k} value={String(v)} />)}
    </Section>
  );
}

export default function AnalysisResult({ data, tab }: { data: D; tab: string }) {
  if (tab === "Overview") return <Overview d={data} />;
  if (tab === "Integrity") return <Integrity d={data} />;
  if (tab === "Valuation") return <Valuation d={data} />;
  if (tab === "Macro") return <Macro d={data} />;
  if (tab === "Raw") return (
    <Section title="Raw JSON" color={C.sub}>
      <pre style={{ color:C.text, fontSize:11, overflow:"auto", maxHeight:500 }}>
        {JSON.stringify(data, null, 2)}
      </pre>
    </Section>
  );
  return null;
}