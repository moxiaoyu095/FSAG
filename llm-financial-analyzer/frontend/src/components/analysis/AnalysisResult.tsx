import type { ReactNode } from "react";

import type { StreamingState } from "../../hooks/useStreamingText";
import type {
  SymbolAnalysis,
  AnalysisScores,
  Snapshot,
  MarketData,
  CashFlows,
  Valuation,
  ComparisonCurvePoint,
  ValuationMethod,
  RiskSignal,
  MacroPressure,
  FundamentalRatio,
  PriceCurvePoint,
  ArbitrageOpportunity,
} from "../../types";
import LineChart from "./LineChart";

interface StreamingLlm extends StreamingState {
  start: () => void;
  abort: () => void;
}

const C = {
  surface: "var(--surface)",
  strong: "var(--surface-strong)",
  border: "var(--line)",
  text: "var(--text)",
  muted: "var(--muted)",
  teal: "var(--teal)",
  gold: "var(--gold)",
  green: "var(--green)",
  red: "var(--red)",
  blue: "var(--blue)",
};

function num(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function fmtNumber(value: unknown, digits = 2) {
  const parsed = num(value);
  if (parsed === null) return "N/A";
  return parsed.toLocaleString("en-US", { maximumFractionDigits: digits });
}

function fmtPercent(value: unknown) {
  const parsed = num(value);
  if (parsed === null) return "N/A";
  return `${parsed.toFixed(2)}%`;
}

function fmtMoney(value: unknown, currency = "USD") {
  const parsed = num(value);
  if (parsed === null) return "N/A";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(parsed);
}

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section
      style={{
        background: C.surface,
        border: `1px solid ${C.border}`,
        borderRadius: 22,
        padding: 20,
      }}
    >
      <div className="gradient-text dark:gradient-text-dark font-bold mb-4 text-lg">{title}</div>
      {children}
    </section>
  );
}

function KeyValue({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        gap: 16,
        padding: "10px 0",
        borderBottom: `1px solid ${C.border}`,
      }}
    >
      <span style={{ color: C.muted }}>{label}</span>
      <span style={{ color: C.text, fontWeight: 600, textAlign: "right" }}>{value}</span>
    </div>
  );
}

function ScoreBar({ label, score }: { label: string; score?: number }) {
  const parsed = typeof score === "number" ? score : 0;
  const isDarkMode = document.documentElement.classList.contains('dark');
  const tone = isDarkMode ? '#FF9500' : '#007AFF'; // 夜间模式使用橙色，日间模式使用蓝色
  return (
    <div style={{ display: "grid", gridTemplateColumns: "160px 1fr 56px", gap: 12, alignItems: "center" }}>
      <span style={{ color: C.text }}>{label}</span>
      <div style={{ background: isDarkMode ? "rgba(72, 72, 74, 0.5)" : "rgba(145, 173, 191, 0.2)", borderRadius: 999, height: 10, overflow: "hidden" }}>
        <div style={{ width: `${parsed}%`, height: "100%", background: tone }} />
      </div>
      <span style={{ color: tone, fontWeight: 700, textAlign: "right" }}>{parsed.toFixed(0)}</span>
    </div>
  );
}

function OverviewTab({ data, streamingLlm }: { data: SymbolAnalysis; streamingLlm?: StreamingLlm }) {
  const snapshot: Snapshot = data.snapshot;
  const market: MarketData = data.market;

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18 }}>
      <Panel title="Scoreboard">
        <div style={{ display: "grid", gap: 14 }}>
          <ScoreBar label="Investability" score={data.investability?.score} />
          <ScoreBar label="Valuation" score={data.scores?.valuation} />
          <ScoreBar label="Quality" score={data.scores?.quality} />
          <ScoreBar label="Financial Safety" score={data.scores?.financial_safety} />
          <ScoreBar label="Market Regime" score={data.scores?.market} />
          <ScoreBar label="Macro" score={data.scores?.macro} />
          <ScoreBar label="Arbitrage" score={data.scores?.arbitrage} />
          <ScoreBar label="Confidence" score={data.scores?.confidence} />
        </div>
      </Panel>

      <Panel title="Snapshot">
        <KeyValue label="Exchange" value={data.exchange || "N/A"} />
        <KeyValue label="Sector" value={snapshot.sector || "N/A"} />
        <KeyValue label="Industry" value={snapshot.industry || "N/A"} />
        <KeyValue label="Country" value={snapshot.country || "N/A"} />
        <KeyValue label="Market Regime" value={market.regime || "N/A"} />
        <KeyValue label="Volatility" value={fmtPercent(market.annualized_volatility_pct)} />
        <KeyValue label="Max Drawdown" value={fmtPercent(market.max_drawdown_pct)} />
        <KeyValue label="52W High" value={fmtMoney(market.week52_high, data.currency || "USD")} />
        <KeyValue label="52W Low" value={fmtMoney(market.week52_low, data.currency || "USD")} />
      </Panel>

      <Panel title="Cash Flows">
        <KeyValue label="Operating Cash Flow" value={fmtMoney(data.fundamentals?.cash_flows?.operating_cashflow, data.currency || "USD")} />
        <KeyValue label="Investing Cash Flow" value={fmtMoney(data.fundamentals?.cash_flows?.investing_cashflow, data.currency || "USD")} />
        <KeyValue label="Financing Cash Flow" value={fmtMoney(data.fundamentals?.cash_flows?.financing_cashflow, data.currency || "USD")} />
        <KeyValue label="Capital Expenditure" value={fmtMoney(data.fundamentals?.cash_flows?.capital_expenditure, data.currency || "USD")} />
        <KeyValue label="Free Cash Flow" value={fmtMoney(data.fundamentals?.cash_flows?.free_cashflow, data.currency || "USD")} />
      </Panel>

      <Panel title="Qwen Explanation">
        <StreamingLlmPanel streamingLlm={streamingLlm} />
      </Panel>
    </div>
  );
}

function StreamingLlmPanel({ streamingLlm }: { streamingLlm?: StreamingLlm }) {
  if (!streamingLlm) {
    return <div style={{ color: C.muted, lineHeight: 1.7 }}>LLM explanation is not available.</div>;
  }

  const { text, streaming, done, error, start, abort } = streamingLlm;

  if (error) {
    return (
      <div>
        <div style={{ color: C.red, lineHeight: 1.7, marginBottom: 12 }}>{error}</div>
        <button
          onClick={start}
          style={{
            border: `1px solid ${C.border}`,
            borderRadius: 999,
            padding: "8px 16px",
            background: "transparent",
            color: C.teal,
            cursor: "pointer",
          }}
        >
          Retry
        </button>
      </div>
    );
  }

  if (streaming) {
    return (
      <div>
        <div style={{ color: C.text, lineHeight: 1.8, whiteSpace: "pre-wrap", minHeight: 80 }}>
          {text}
          <span style={{ display: "inline-block", width: 6, height: 16, background: C.teal, marginLeft: 2, animation: "blink 1s step-end infinite", verticalAlign: "text-bottom" }} />
        </div>
        <style>{`@keyframes blink { 50% { opacity: 0; } }`}</style>
        <button
          onClick={abort}
          style={{
            marginTop: 12,
            border: `1px solid ${C.border}`,
            borderRadius: 999,
            padding: "6px 14px",
            background: "transparent",
            color: C.muted,
            cursor: "pointer",
            fontSize: 12,
          }}
        >
          Stop generating
        </button>
      </div>
    );
  }

  if (done && text) {
    return (
      <div>
        <div style={{ color: C.text, lineHeight: 1.8, whiteSpace: "pre-wrap" }}>{text}</div>
        <button
          onClick={start}
          style={{
            marginTop: 12,
            border: `1px solid ${C.border}`,
            borderRadius: 999,
            padding: "6px 14px",
            background: "transparent",
            color: C.muted,
            cursor: "pointer",
            fontSize: 12,
          }}
        >
          Regenerate
        </button>
      </div>
    );
  }

  // Waiting to start
  return (
    <div style={{ color: C.muted, lineHeight: 1.7, display: "flex", alignItems: "center", gap: 8 }}>
      <span style={{ display: "inline-block", width: 8, height: 8, borderRadius: "50%", background: C.teal, animation: "blink 1.2s ease-in-out infinite" }} />
      Generating AI explanation...
      <style>{`@keyframes blink { 50% { opacity: 0.3; } }`}</style>
    </div>
  );
}

function ValuationTab({ data }: { data: SymbolAnalysis }) {
  const valuation: Valuation = data.valuation;
  const curve: ComparisonCurvePoint[] = valuation.comparison_curve;
  const methods: ValuationMethod[] = valuation.methods;

  return (
    <div style={{ display: "grid", gap: 18 }}>
      <Panel title="Intrinsic Value Curve">
        <div style={{ marginBottom: 16, display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}>
          <div style={{ background: C.strong, borderRadius: 16, padding: 14, border: `1px solid ${C.border}` }}>
            <div style={{ color: C.muted, fontSize: 12 }}>Blended Fair Value</div>
            <div style={{ marginTop: 6, fontSize: 24, fontWeight: 700 }}>
              {fmtMoney(valuation.blended_fair_value, data.currency || "USD")}
            </div>
          </div>
          <div style={{ background: C.strong, borderRadius: 16, padding: 14, border: `1px solid ${C.border}` }}>
            <div style={{ color: C.muted, fontSize: 12 }}>Valuation Gap</div>
            <div style={{ marginTop: 6, fontSize: 24, fontWeight: 700, color: num(valuation.valuation_gap_pct) && num(valuation.valuation_gap_pct)! >= 0 ? C.green : C.red }}>
              {fmtPercent(valuation.valuation_gap_pct)}
            </div>
          </div>
          <div style={{ background: C.strong, borderRadius: 16, padding: 14, border: `1px solid ${C.border}` }}>
            <div style={{ color: C.muted, fontSize: 12 }}>Bear / Bull</div>
            <div style={{ marginTop: 6, fontSize: 18, fontWeight: 700 }}>
              {fmtMoney(valuation.bands?.bear, data.currency || "USD")} / {fmtMoney(valuation.bands?.bull, data.currency || "USD")}
            </div>
          </div>
        </div>

        <LineChart
          points={curve}
          series={[
            { key: "market_price", label: "Market Price", color: C.blue },
            { key: "intrinsic_value", label: "Intrinsic Value", color: C.gold },
            { key: "bear_value", label: "Bear Case", color: "rgba(255,126,107,0.9)", dashed: true },
            { key: "bull_value", label: "Bull Case", color: "rgba(99,212,131,0.9)", dashed: true },
          ]}
        />
      </Panel>

      <Panel title="Valuation Methods">
        <div style={{ display: "grid", gap: 12 }}>
          {methods.length > 0 ? (
            methods.map((method: ValuationMethod) => (
              <div
                key={method.key}
                style={{
                  border: `1px solid ${C.border}`,
                  borderRadius: 18,
                  background: C.strong,
                  padding: 16,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                  <div>
                    <div style={{ color: C.text, fontWeight: 700 }}>{method.label}</div>
                    <div style={{ color: C.muted, marginTop: 6, lineHeight: 1.6 }}>{method.detail}</div>
                  </div>
                  <div style={{ textAlign: "right" }}>
                    <div style={{ color: C.muted, fontSize: 12 }}>Fair Value</div>
                    <div style={{ color: C.gold, fontSize: 20, fontWeight: 700 }}>
                      {fmtMoney(method.fair_value, data.currency || "USD")}
                    </div>
                  </div>
                </div>
              </div>
            ))
          ) : (
            <div style={{ color: C.muted }}>
              This asset class does not yet have a public-data intrinsic valuation model in the current MVP.
            </div>
          )}
        </div>
      </Panel>
    </div>
  );
}

function RiskTab({ data }: { data: SymbolAnalysis }) {
  const signals: RiskSignal[] = data.financial_risk.signals;
  const pressures: MacroPressure[] = data.macro.pressures;
  const ratios: FundamentalRatio[] = data.fundamentals.ratios;

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1.1fr 0.9fr", gap: 18 }}>
      <Panel title="Risk Signals">
        <div style={{ display: "grid", gap: 12 }}>
          {signals.map((signal: RiskSignal, index: number) => {
            const tone = signal.severity === "high" ? C.red : signal.severity === "moderate" ? C.gold : C.green;
            return (
              <div
                key={`${signal.title}-${index}`}
                style={{
                  borderRadius: 18,
                  border: `1px solid ${C.border}`,
                  padding: 16,
                  background: C.strong,
                }}
              >
                <div style={{ color: tone, fontWeight: 700 }}>{signal.title}</div>
                <div style={{ color: C.text, marginTop: 8, lineHeight: 1.6 }}>{signal.detail}</div>
                <div style={{ color: C.muted, marginTop: 10, fontSize: 12 }}>
                  {signal.category} / {signal.severity}
                </div>
              </div>
            );
          })}
        </div>
      </Panel>

      <div style={{ display: "grid", gap: 18 }}>
        <Panel title="Macro Pressure">
          <div style={{ display: "grid", gap: 12 }}>
            {pressures.map((pressure: MacroPressure) => (
              <div key={pressure.factor}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                  <span style={{ color: C.text }}>{pressure.factor}</span>
                  <span style={{ color: C.muted }}>{fmtNumber(pressure.pressure, 0)}</span>
                </div>
                <div style={{ background: "rgba(145,173,191,0.12)", borderRadius: 999, height: 8, overflow: "hidden" }}>
                  <div style={{ width: `${pressure.pressure}%`, height: "100%", background: C.gold }} />
                </div>
                <div style={{ color: C.muted, marginTop: 6, fontSize: 12, lineHeight: 1.5 }}>{pressure.note}</div>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Core Ratios">
          <div style={{ maxHeight: 420, overflow: "auto", paddingRight: 4 }}>
            {ratios.map((ratio: FundamentalRatio) => (
              <KeyValue
                key={ratio.label}
                label={ratio.label}
                value={`${fmtNumber(ratio.value, ratio.suffix === "%" ? 2 : 2)}${ratio.suffix || ""}`}
              />
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}

function MarketTab({ data }: { data: SymbolAnalysis }) {
  const marketCurve: PriceCurvePoint[] = data.market.price_curve;
  const opportunities: ArbitrageOpportunity[] = data.arbitrage.opportunities;

  return (
    <div style={{ display: "grid", gap: 18 }}>
      <Panel title="Market Price History">
        <LineChart
          points={marketCurve}
          series={[{ key: "price", label: "Price", color: C.blue }]}
        />
      </Panel>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18 }}>
        <Panel title="Return Snapshot">
          <KeyValue label="1M" value={fmtPercent(data.market?.returns_pct?.["1m"])} />
          <KeyValue label="3M" value={fmtPercent(data.market?.returns_pct?.["3m"])} />
          <KeyValue label="6M" value={fmtPercent(data.market?.returns_pct?.["6m"])} />
          <KeyValue label="1Y" value={fmtPercent(data.market?.returns_pct?.["1y"])} />
          <KeyValue label="MA50" value={fmtMoney(data.market?.ma50, data.currency || "USD")} />
          <KeyValue label="MA200" value={fmtMoney(data.market?.ma200, data.currency || "USD")} />
        </Panel>

        <Panel title="Arbitrage Scan">
          <div style={{ color: C.muted, marginBottom: 14, lineHeight: 1.6 }}>{data.arbitrage?.note}</div>
          {opportunities.length > 0 ? (
            <div style={{ display: "grid", gap: 10 }}>
              {opportunities.map((item: ArbitrageOpportunity, index: number) => (
                <div
                  key={`${item.expiry}-${item.strike}-${index}`}
                  style={{
                    borderRadius: 16,
                    border: `1px solid ${C.border}`,
                    background: C.strong,
                    padding: 14,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                    <div>
                      <div style={{ color: C.text, fontWeight: 700 }}>
                        {item.strategy} / {item.expiry}
                      </div>
                      <div style={{ color: C.muted, marginTop: 6 }}>
                        Strike {fmtNumber(item.strike)} / Gap {fmtPercent(item.gap_pct_of_spot)}
                      </div>
                    </div>
                    <div style={{ color: C.gold, fontWeight: 700 }}>{item.liquidity_proxy}</div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ color: C.text }}>No actionable opportunity passed the current threshold.</div>
          )}
        </Panel>
      </div>
    </div>
  );
}

export default function AnalysisResult({ data, tab, streamingLlm }: { data: SymbolAnalysis; tab: string; streamingLlm?: StreamingLlm }) {
  if (tab === "Overview") return <OverviewTab data={data} streamingLlm={streamingLlm} />;
  if (tab === "Valuation") return <ValuationTab data={data} />;
  if (tab === "Risk") return <RiskTab data={data} />;
  if (tab === "Market") return <MarketTab data={data} />;
  return (
    <Panel title="Raw JSON">
      <pre style={{ margin: 0, color: C.text, fontSize: 12, lineHeight: 1.6, whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
        {JSON.stringify(data, null, 2)}
      </pre>
    </Panel>
  );
}
