import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Cell } from "recharts";
import type { AnalysisResponse, DerivativesResponse, WeatherResponse, FraudFlag } from "../../types";

const C = {
  surface: "#181825", card: "#313244", border: "#45475a", text: "#cdd6f4",
  sub: "#6c7086", blue: "#89b4fa", green: "#a6e3a1", yellow: "#f9e2af",
  red: "#f38ba8", orange: "#fab387", purple: "#cba6f7", cyan: "#74c7ec",
};

function Row({ label, value, color }: { label: string; value: unknown; color?: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", padding: "5px 0", borderBottom: `1px solid ${C.border}` }}>
      <span style={{ color: C.sub, fontSize: 13 }}>{label}</span>
      <span style={{ color: color || C.text, fontSize: 13, fontWeight: 600 }}>{String(value ?? "N/A")}</span>
    </div>
  );
}

function Section({ title, children, color }: { title: string; children: React.ReactNode; color?: string }) {
  return (
    <div style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 10, padding: 20, marginBottom: 16 }}>
      <div style={{ color: color || C.blue, fontWeight: 700, marginBottom: 12 }}>{title}</div>
      {children}
    </div>
  );
}

function scoreColor(s: number) { return s >= 70 ? C.green : s >= 50 ? C.yellow : C.red; }

function fmt(v: number | null | undefined): string {
  if (v == null) return "N/A";
  const a = Math.abs(v);
  if (a >= 1e12) return `${(v / 1e12).toFixed(2)}T`;
  if (a >= 1e9) return `${(v / 1e9).toFixed(2)}B`;
  if (a >= 1e6) return `${(v / 1e6).toFixed(2)}M`;
  return v.toLocaleString(undefined, { maximumFractionDigits: 2 });
}

function pct(v: number | null | undefined): string {
  if (v == null) return "N/A";
  return `${(v * 100).toFixed(2)}%`;
}

// ════════════════════ OVERVIEW TAB ════════════════════

function Overview({ d }: { d: AnalysisResponse }) {
  const p = d.price;
  const f = d.financials;
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
      <Section title="Market Data" color={C.blue}>
        <Row label="Symbol" value={d.symbol} />
        <Row label="Company" value={d.company?.name} />
        <Row label="Asset Type" value={d.quote_type} />
        <Row label="Price" value={p?.current != null ? `$${p.current.toFixed(2)}` : "N/A"} />
        <Row label="Change" value={p?.change != null ? `${p.change >= 0 ? "+" : ""}${p.change.toFixed(2)}` : "N/A"}
          color={(p?.change ?? 0) >= 0 ? C.green : C.red} />
        <Row label="Change %" value={p?.change_pct != null ? `${p.change_pct.toFixed(2)}%` : "N/A"}
          color={(p?.change_pct ?? 0) >= 0 ? C.green : C.red} />
        <Row label="Volume" value={fmt(p?.volume)} />
        <Row label="52W High" value={p?.week52_high?.toFixed(2)} />
        <Row label="52W Low" value={p?.week52_low?.toFixed(2)} />
        <Row label="50-Day MA" value={f?.ma50?.toFixed(2)} />
        <Row label="200-Day MA" value={f?.ma200?.toFixed(2)} />
      </Section>
      <Section title="Financials" color={C.purple}>
        <Row label="Market Cap" value={fmt(f?.market_cap)} />
        <Row label="Revenue" value={fmt(f?.total_revenue)} />
        <Row label="Net Income" value={fmt(f?.net_income)} />
        <Row label="EBITDA" value={fmt(f?.ebitda)} />
        <Row label="FCF" value={fmt(f?.free_cashflow)} />
        <Row label="P/E" value={f?.trailing_pe?.toFixed(2)} />
        <Row label="Forward P/E" value={f?.forward_pe?.toFixed(2)} />
        <Row label="P/B" value={f?.price_to_book?.toFixed(2)} />
        <Row label="EPS" value={f?.trailing_eps?.toFixed(2)} />
        <Row label="ROE" value={pct(f?.roe)} />
        <Row label="ROA" value={pct(f?.roa)} />
        <Row label="Gross Margin" value={pct(f?.gross_margins)} />
        <Row label="Profit Margin" value={pct(f?.profit_margins)} />
        <Row label="Beta" value={f?.beta?.toFixed(2)} />
        <Row label="Dividend Yield" value={pct(f?.dividend_yield)} />
        <Row label="Debt/Assets" value={f?.total_debt && f?.total_assets ? pct(f.total_debt / f.total_assets) : "N/A"} />
      </Section>
    </div>
  );
}

// ════════════════════ INTEGRITY TAB ════════════════════

function FlagList({ flags }: { flags: FraudFlag[] }) {
  return (
    <div>
      {flags.map((f, i) => (
        <div key={i} style={{ padding: "4px 0", fontSize: 12, color: f.icon === "err" ? C.red : f.icon === "warn" ? C.yellow : C.green }}>
          {f.icon === "err" ? "✗" : f.icon === "warn" ? "⚠" : "✓"} {f.msg}
        </div>
      ))}
    </div>
  );
}

function BenfordChart({ dist }: { dist: Record<string, { observed: number; expected: number }> }) {
  const data = Object.entries(dist).map(([digit, { observed, expected }]) => ({
    digit, observed: +(observed * 100).toFixed(1), expected: +(expected * 100).toFixed(1),
  }));
  return (
    <ResponsiveContainer width="100%" height={200}>
      <BarChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={C.border} />
        <XAxis dataKey="digit" stroke={C.sub} fontSize={12} />
        <YAxis stroke={C.sub} fontSize={11} />
        <Tooltip contentStyle={{ background: C.card, border: `1px solid ${C.border}`, borderRadius: 6, color: C.text }} />
        <Bar dataKey="expected" fill={C.blue} name="Expected %" opacity={0.5} />
        <Bar dataKey="observed" fill={C.green} name="Observed %" />
      </BarChart>
    </ResponsiveContainer>
  );
}

function Integrity({ d }: { d: AnalysisResponse }) {
  const b = d.integrity?.benford;
  const fr = d.integrity?.fraud;
  const co = d.integrity?.compliance;
  return (
    <div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 16 }}>
        <Section title="Benford's Law Analysis" color={C.blue}>
          {b ? <>
            <Row label="Score" value={`${b.score}/100`} color={scoreColor(b.score)} />
            <Row label="Chi-Square" value={b.chi2?.toFixed(3)} />
            <Row label="MAD" value={b.mad?.toFixed(4)} />
            <Row label="Samples" value={b.n} />
            <div style={{ color: C.sub, fontSize: 12, marginTop: 8 }}>{b.detail}</div>
            {b.flags?.map((f, i) => <div key={i} style={{ color: C.red, fontSize: 12, marginTop: 4 }}>⚠ {f}</div>)}
          </> : <span style={{ color: C.sub }}>N/A</span>}
        </Section>
        <Section title="Cash Flow Quality" color={C.orange}>
          {fr ? <>
            <Row label="Score" value={`${fr.score}/100`} color={scoreColor(fr.score)} />
            <Row label="OCF Quality" value={fr.ocf_quality?.toFixed(2)} />
            <Row label="Receivable Days" value={fr.receivables_days?.toFixed(0)} />
            <Row label="Inventory Days" value={fr.inventory_days?.toFixed(0)} />
            <FlagList flags={fr.flags} />
          </> : <span style={{ color: C.sub }}>N/A</span>}
        </Section>
        <Section title="Compliance" color={C.yellow}>
          {co ? <>
            <Row label="Score" value={`${co.score}/100`} color={scoreColor(co.score)} />
            <Row label="Exchange" value={co.exchange} />
            <Row label="Currency" value={co.currency} />
            <FlagList flags={co.flags} />
          </> : <span style={{ color: C.sub }}>N/A</span>}
        </Section>
      </div>
      {/* Benford Distribution Chart */}
      {b?.dist && Object.keys(b.dist).length > 0 && (
        <Section title="Benford's Law First-Digit Distribution" color={C.cyan}>
          <BenfordChart dist={b.dist} />
        </Section>
      )}
    </div>
  );
}

// ════════════════════ VALUATION TAB ════════════════════

function ValuationChart({ data, currentPrice }: { data: AnalysisResponse; currentPrice: number }) {
  const val = data.valuation;
  if (!val) return null;
  const methods: { name: string; value: number }[] = [];
  for (const [, v] of Object.entries(val)) {
    if (v && typeof v === "object" && "fair_value" in v && !v.error && typeof v.fair_value === "number" && v.fair_value > 0) {
      methods.push({ name: (v.method as string).replace(/ \(.*\)/, ""), value: v.fair_value });
    }
  }
  if (methods.length === 0) return null;
  methods.push({ name: "Market Price", value: currentPrice });
  methods.sort((a, b) => b.value - a.value);

  return (
    <ResponsiveContainer width="100%" height={Math.max(200, methods.length * 36)}>
      <BarChart data={methods} layout="vertical" margin={{ top: 5, right: 30, left: 90, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={C.border} />
        <XAxis type="number" stroke={C.sub} fontSize={11} />
        <YAxis type="category" dataKey="name" stroke={C.sub} fontSize={11} width={80} />
        <Tooltip contentStyle={{ background: C.card, border: `1px solid ${C.border}`, borderRadius: 6, color: C.text }}
          formatter={(v: number) => [`$${v.toFixed(2)}`, "Value"]} />
        <Bar dataKey="value" radius={[0, 4, 4, 0]}>
          {methods.map((m) => (
            <Cell key={m.name} fill={m.name === "Market Price" ? C.yellow : m.value > currentPrice ? C.green : C.red} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

function Valuation({ d }: { d: AnalysisResponse }) {
  const val = d.valuation;
  const price = d.price?.current || 0;
  const intrinsic = d.investability?.intrinsic_value;

  return (
    <div>
      {/* Intrinsic Value Summary */}
      {intrinsic && (
        <Section title="Intrinsic Value vs Market Price" color={C.cyan}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 12, marginBottom: 16 }}>
            <div style={{ background: C.card, borderRadius: 8, padding: 12, textAlign: "center" }}>
              <div style={{ color: C.sub, fontSize: 11 }}>Market Price</div>
              <div style={{ color: C.text, fontSize: 18, fontWeight: 700 }}>${price.toFixed(2)}</div>
            </div>
            <div style={{ background: C.card, borderRadius: 8, padding: 12, textAlign: "center" }}>
              <div style={{ color: C.sub, fontSize: 11 }}>Fair Value (Composite)</div>
              <div style={{ color: C.blue, fontSize: 18, fontWeight: 700 }}>
                ${intrinsic.composite_fair_value?.toFixed(2) ?? "N/A"}
              </div>
            </div>
            <div style={{ background: C.card, borderRadius: 8, padding: 12, textAlign: "center" }}>
              <div style={{ color: C.sub, fontSize: 11 }}>Upside</div>
              <div style={{ color: (intrinsic.upside_pct ?? 0) > 0 ? C.green : C.red, fontSize: 18, fontWeight: 700 }}>
                {intrinsic.upside_pct != null ? `${intrinsic.upside_pct > 0 ? "+" : ""}${intrinsic.upside_pct.toFixed(1)}%` : "N/A"}
              </div>
            </div>
            <div style={{ background: C.card, borderRadius: 8, padding: 12, textAlign: "center" }}>
              <div style={{ color: C.sub, fontSize: 11 }}>Verdict</div>
              <div style={{ color: C.yellow, fontSize: 14, fontWeight: 700 }}>{intrinsic.verdict}</div>
            </div>
          </div>
        </Section>
      )}

      {/* Value Curve Chart */}
      {price > 0 && (
        <Section title="Valuation Comparison Curve" color={C.purple}>
          <ValuationChart data={d} currentPrice={price} />
        </Section>
      )}

      {/* Individual Methods */}
      {val && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
          {(Object.entries(val) as [string, Record<string, unknown>][]).map(([k, v]) => {
            if (!v || typeof v !== "object") return null;
            const hasError = !!v.error;
            return (
              <Section key={k} title={String(v.method || k.toUpperCase())} color={hasError ? C.sub : C.purple}>
                {hasError ? (
                  <div style={{ color: C.sub, fontSize: 12 }}>{String(v.error)}</div>
                ) : (
                  Object.entries(v).filter(([key]) => key !== "method" && key !== "projections").map(([lbl, val]) => (
                    <Row key={lbl} label={lbl.replace(/_/g, " ")}
                      value={typeof val === "number" ? (lbl.includes("value") || lbl.includes("eps") || lbl.includes("bvps") ? `$${val.toFixed(2)}` : val.toFixed(4)) : typeof val === "object" ? JSON.stringify(val) : String(val)} />
                  ))
                )}
              </Section>
            );
          })}
        </div>
      )}
    </div>
  );
}

// ════════════════════ INVESTABILITY TAB ════════════════════

function InvestabilityRadar({ data }: { data: AnalysisResponse }) {
  const inv = data.investability;
  if (!inv?.components) return null;
  const radarData = Object.entries(inv.components).map(([k, v]) => ({
    name: k.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()),
    score: v.score,
    weight: v.weight * 100,
  }));
  return (
    <ResponsiveContainer width="100%" height={300}>
      <RadarChart data={radarData}>
        <PolarGrid stroke={C.border} />
        <PolarAngleAxis dataKey="name" stroke={C.sub} fontSize={11} />
        <PolarRadiusAxis domain={[0, 100]} stroke={C.border} fontSize={10} />
        <Radar name="Score" dataKey="score" stroke={C.blue} fill={C.blue} fillOpacity={0.3} />
      </RadarChart>
    </ResponsiveContainer>
  );
}

function Investability({ d }: { d: AnalysisResponse }) {
  const inv = d.investability;
  const risk = d.risk_normalized;
  if (!inv) return <span style={{ color: C.sub }}>No investability data.</span>;

  return (
    <div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        <Section title="Investability Score" color={C.green}>
          <div style={{ textAlign: "center", padding: "16px 0" }}>
            <div style={{ fontSize: 48, fontWeight: 900, color: inv.score >= 65 ? C.green : inv.score >= 50 ? C.yellow : C.red }}>
              {inv.score.toFixed(1)}
            </div>
            <div style={{ color: C.sub, fontSize: 14 }}>Grade: <span style={{ color: C.blue, fontWeight: 700 }}>{inv.grade}</span></div>
            <div style={{ color: C.yellow, fontSize: 16, fontWeight: 600, marginTop: 4 }}>{inv.recommendation}</div>
          </div>
          {inv.components && Object.entries(inv.components).map(([k, v]) => (
            <div key={k} style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
              <span style={{ color: C.sub, fontSize: 12, width: 120 }}>{k.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase())}</span>
              <div style={{ flex: 1, background: C.card, borderRadius: 4, height: 14, overflow: "hidden" }}>
                <div style={{ width: `${v.score}%`, background: scoreColor(v.score), height: "100%", borderRadius: 4 }} />
              </div>
              <span style={{ color: scoreColor(v.score), fontSize: 12, fontWeight: 600, width: 32 }}>{v.score}</span>
              <span style={{ color: C.sub, fontSize: 10, width: 30 }}>{(v.weight * 100).toFixed(0)}%</span>
            </div>
          ))}
        </Section>

        <Section title="Risk Profile (Normalized 0-1)" color={C.red}>
          {risk ? <>
            <div style={{ textAlign: "center", padding: "8px 0", marginBottom: 12 }}>
              <span style={{ fontSize: 28, fontWeight: 800, color: risk.overall < 0.4 ? C.green : risk.overall < 0.6 ? C.yellow : C.red }}>
                {risk.overall.toFixed(3)}
              </span>
              <div style={{ color: C.sub, fontSize: 12 }}>Overall Risk Score</div>
            </div>
            {["market_risk", "financial_risk", "operational_risk", "liquidity_risk", "valuation_risk"].map(k => {
              const v = (risk as unknown as Record<string, number>)[k] ?? 0.5;
              return (
                <div key={k} style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                  <span style={{ color: C.sub, fontSize: 12, width: 110 }}>{k.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase())}</span>
                  <div style={{ flex: 1, background: C.card, borderRadius: 4, height: 14, overflow: "hidden" }}>
                    <div style={{ width: `${v * 100}%`, background: v < 0.4 ? C.green : v < 0.6 ? C.yellow : C.red, height: "100%" }} />
                  </div>
                  <span style={{ color: v < 0.4 ? C.green : v < 0.6 ? C.yellow : C.red, fontSize: 12, fontWeight: 600, width: 40 }}>
                    {v.toFixed(3)}
                  </span>
                </div>
              );
            })}
            {risk.details?.map((d, i) => (
              <div key={i} style={{ color: C.sub, fontSize: 11, marginTop: 4 }}>{d}</div>
            ))}
          </> : <span style={{ color: C.sub }}>N/A</span>}
        </Section>
      </div>

      {/* Radar chart */}
      <Section title="Investability Radar" color={C.blue}>
        <InvestabilityRadar data={d} />
      </Section>
    </div>
  );
}

// ════════════════════ MACRO TAB ════════════════════

function Macro({ d }: { d: AnalysisResponse }) {
  const macro = d.macro;
  if (!macro) return <span style={{ color: C.sub }}>No macro data.</span>;
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
      {Object.entries(macro).map(([category, factors]) => (
        <Section key={category} title={category} color={C.orange}>
          {Array.isArray(factors)
            ? factors.map((f, i) => <div key={i} style={{ color: C.text, fontSize: 12, padding: "4px 0", borderBottom: `1px solid ${C.border}` }}>• {f}</div>)
            : <Row label="" value={String(factors)} />}
        </Section>
      ))}
    </div>
  );
}

// ════════════════════ DERIVATIVES TAB ════════════════════

function DerivativesTab({ data }: { data: DerivativesResponse | null }) {
  if (!data) return <div style={{ color: C.sub, padding: 20 }}>Click "Load Derivatives" to analyze options chain.</div>;
  return (
    <div>
      <Section title={`Derivatives Analysis - ${data.symbol}`} color={C.cyan}>
        <Row label="Spot Price" value={`$${data.spot_price?.toFixed(2)}`} />
        <Row label="Options Dates" value={data.options_dates?.length || 0} />
        <Row label="Options Analyzed" value={data.summary?.total_options_analyzed || 0} />
        <Row label="Arbitrage Opportunities" value={data.summary?.arbitrage_count || 0}
          color={data.summary?.arbitrage_count > 0 ? C.green : C.sub} />
      </Section>

      {data.arbitrage_opportunities?.length > 0 && (
        <Section title="Arbitrage Opportunities" color={C.green}>
          {data.arbitrage_opportunities.map((a, i) => (
            <div key={i} style={{ background: C.card, borderRadius: 8, padding: 12, marginBottom: 8 }}>
              <div style={{ color: C.green, fontWeight: 700, fontSize: 13 }}>{a.type} @ Strike ${a.strike}</div>
              <Row label="Expiry" value={a.expiry} />
              <Row label="Call Price" value={`$${a.call_price.toFixed(2)}`} />
              <Row label="Put Price" value={`$${a.put_price.toFixed(2)}`} />
              <Row label="Deviation" value={`${a.deviation.toFixed(4)} (${a.deviation_pct.toFixed(2)}%)`} color={C.yellow} />
              <Row label="Strategy" value={a.strategy} color={C.green} />
            </div>
          ))}
        </Section>
      )}

      {data.options_analysis?.length > 0 && (
        <Section title="Options Chain Analysis (Top Strikes)" color={C.purple}>
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
              <thead>
                <tr style={{ borderBottom: `2px solid ${C.border}` }}>
                  {["Strike", "IV", "Call Mkt", "Call Theo", "Put Mkt", "Put Theo", "Delta(C)", "Gamma", "Theta(C)", "Vega"].map(h => (
                    <th key={h} style={{ color: C.sub, padding: "6px 8px", textAlign: "right" }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.options_analysis.slice(0, 15).map((o, i) => (
                  <tr key={i} style={{ borderBottom: `1px solid ${C.border}` }}>
                    <td style={{ padding: "4px 8px", color: C.text, textAlign: "right" }}>${o.strike.toFixed(2)}</td>
                    <td style={{ padding: "4px 8px", color: C.yellow, textAlign: "right" }}>{(o.iv * 100).toFixed(1)}%</td>
                    <td style={{ padding: "4px 8px", color: C.text, textAlign: "right" }}>${o.call_market?.toFixed(2)}</td>
                    <td style={{ padding: "4px 8px", color: C.blue, textAlign: "right" }}>${o.call_theoretical?.toFixed(2)}</td>
                    <td style={{ padding: "4px 8px", color: C.text, textAlign: "right" }}>${o.put_market?.toFixed(2)}</td>
                    <td style={{ padding: "4px 8px", color: C.blue, textAlign: "right" }}>${o.put_theoretical?.toFixed(2)}</td>
                    <td style={{ padding: "4px 8px", color: C.green, textAlign: "right" }}>{o.greeks?.delta_call?.toFixed(3)}</td>
                    <td style={{ padding: "4px 8px", color: C.orange, textAlign: "right" }}>{o.greeks?.gamma?.toFixed(5)}</td>
                    <td style={{ padding: "4px 8px", color: C.red, textAlign: "right" }}>{o.greeks?.theta_call?.toFixed(4)}</td>
                    <td style={{ padding: "4px 8px", color: C.purple, textAlign: "right" }}>{o.greeks?.vega?.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>
      )}

      {data.basis_arbitrage && (
        <Section title="Futures Basis Arbitrage" color={C.orange}>
          <Row label="Future Price" value={`$${data.basis_arbitrage.future_price.toFixed(2)}`} />
          <Row label="Index Price" value={`$${data.basis_arbitrage.index_price.toFixed(2)}`} />
          <Row label="Basis" value={`${data.basis_arbitrage.basis.toFixed(4)} (${data.basis_arbitrage.basis_pct.toFixed(2)}%)`} />
          <Row label="Arbitrage" value={data.basis_arbitrage.arbitrage ? "YES" : "No"}
            color={data.basis_arbitrage.arbitrage ? C.green : C.sub} />
          <Row label="Strategy" value={data.basis_arbitrage.strategy} />
        </Section>
      )}
    </div>
  );
}

// ════════════════════ WEATHER TAB ════════════════════

function WeatherTab({ data }: { data: WeatherResponse | null }) {
  if (!data) return <div style={{ color: C.sub, padding: 20 }}>Click "Load Weather" to analyze weather impact.</div>;
  if (!data.supported) return <div style={{ color: C.sub, padding: 20 }}>{data.message}</div>;

  return (
    <div>
      <Section title={`Weather-Commodity Correlation - ${data.symbol}`} color={C.orange}>
        <Row label="Category" value={data.category} />
        <Row label="Overall Weather Risk" value={data.overall_weather_risk}
          color={scoreColor(100 - (data.overall_weather_risk || 50))} />
        <Row label="Risk Level" value={data.risk_level}
          color={data.risk_level === "High" ? C.red : data.risk_level === "Moderate" ? C.yellow : C.green} />
      </Section>

      {data.impact_factors && Object.keys(data.impact_factors).length > 0 && (
        <Section title="Weather Impact Factors" color={C.yellow}>
          {Object.entries(data.impact_factors).map(([event, impact]) => (
            <div key={event} style={{ padding: "6px 0", borderBottom: `1px solid ${C.border}` }}>
              <span style={{ color: C.red, fontWeight: 600, fontSize: 13 }}>{event}: </span>
              <span style={{ color: C.text, fontSize: 12 }}>{impact}</span>
            </div>
          ))}
        </Section>
      )}

      {data.regions && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 16 }}>
          {data.regions.map((r, i) => (
            <Section key={i} title={r.region} color={r.status === "ok" ? C.blue : C.sub}>
              {r.status === "ok" ? <>
                <Row label="Avg Temp" value={`${r.stats.avg_temp}°C`} />
                <Row label="Temp Volatility" value={r.stats.temp_volatility?.toFixed(1)} />
                <Row label="Precipitation" value={`${r.stats.total_precipitation_mm}mm`} />
                <Row label="Rain Days" value={r.stats.rain_days} />
                <Row label="Extreme Heat Days" value={r.stats.extreme_heat_days}
                  color={r.stats.extreme_heat_days > 10 ? C.red : C.green} />
                <Row label="Frost Days" value={r.stats.frost_days}
                  color={r.stats.frost_days > 15 ? C.red : C.green} />
                <Row label="Risk Score" value={r.risk.risk_score}
                  color={scoreColor(100 - r.risk.risk_score)} />
                <Row label="Risk Level" value={r.risk.risk_level}
                  color={r.risk.risk_level === "High" ? C.red : C.yellow} />
                {r.risk.factors.map((f, j) => (
                  <div key={j} style={{ color: C.yellow, fontSize: 11, marginTop: 4 }}>⚠ {f}</div>
                ))}
              </> : <span style={{ color: C.sub }}>Data unavailable</span>}
            </Section>
          ))}
        </div>
      )}
    </div>
  );
}

// ════════════════════ MAIN EXPORT ════════════════════

export default function AnalysisResult({
  data, tab, derivatives, weather,
}: {
  data: AnalysisResponse;
  tab: string;
  derivatives: DerivativesResponse | null;
  weather: WeatherResponse | null;
}) {
  if (tab === "Overview") return <Overview d={data} />;
  if (tab === "Integrity") return <Integrity d={data} />;
  if (tab === "Valuation") return <Valuation d={data} />;
  if (tab === "Investability") return <Investability d={data} />;
  if (tab === "Macro") return <Macro d={data} />;
  if (tab === "Derivatives") return <DerivativesTab data={derivatives} />;
  if (tab === "Weather") return <WeatherTab data={weather} />;
  if (tab === "Raw") return (
    <Section title="Raw JSON" color={C.sub}>
      <pre style={{ color: C.text, fontSize: 11, overflow: "auto", maxHeight: 500 }}>
        {JSON.stringify(data, null, 2)}
      </pre>
    </Section>
  );
  return null;
}
