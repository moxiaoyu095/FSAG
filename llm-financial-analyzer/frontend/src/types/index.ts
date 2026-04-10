// ══════════════════════ Backend API Types ══════════════════════
// Matches the exact structure returned by the backend API

// ── LLM Provider Types ──
export type LLMProvider = "openai" | "anthropic" | "gemini" | "qwen" | "deepseek" | "zhipu" | "ernie";
export type Sentiment = "bullish" | "neutral" | "bearish";

export interface ProviderMeta { label: string; description: string; region: "global" | "china"; }

export const PROVIDER_META: Record<LLMProvider, ProviderMeta> = {
  openai:    { label: "OpenAI GPT",       description: "GPT-4o",                region: "global" },
  anthropic: { label: "Anthropic Claude", description: "Claude 3.5 Sonnet",     region: "global" },
  gemini:    { label: "Google Gemini",    description: "Gemini 1.5 Pro",        region: "global" },
  qwen:      { label: "Qwen",            description: "Qwen-Max (Alibaba)",    region: "china"  },
  deepseek:  { label: "DeepSeek",        description: "DeepSeek-V3 / R1",      region: "china"  },
  zhipu:     { label: "Zhipu GLM",       description: "GLM-4-Plus",            region: "china"  },
  ernie:     { label: "ERNIE",           description: "ERNIE 4.0 (Baidu)",     region: "china"  },
};

// ── Price Data ──
export interface PriceData {
  current: number | null;
  change: number | null;
  change_pct: number | null;
  open: number | null;
  prev_close: number | null;
  day_high: number | null;
  day_low: number | null;
  week52_high: number | null;
  week52_low: number | null;
  volume: number | null;
  currency: string;
}

// ── Company Info ──
export interface CompanyInfo {
  name: string;
  industry: string | null;
  sector: string | null;
  country: string | null;
  exchange: string | null;
  website: string | null;
  employees: number | null;
  summary: string;
}

// ── Financials ──
export interface FinancialData {
  market_cap: number | null;
  total_revenue: number | null;
  gross_profits: number | null;
  net_income: number | null;
  free_cashflow: number | null;
  operating_cashflow: number | null;
  ebitda: number | null;
  total_cash: number | null;
  total_debt: number | null;
  total_assets: number | null;
  gross_margins: number | null;
  operating_margins: number | null;
  profit_margins: number | null;
  roe: number | null;
  roa: number | null;
  trailing_pe: number | null;
  forward_pe: number | null;
  price_to_book: number | null;
  trailing_eps: number | null;
  forward_eps: number | null;
  dividend_rate: number | null;
  dividend_yield: number | null;
  beta: number | null;
  ma50: number | null;
  ma200: number | null;
  earnings_growth: number | null;
  revenue_growth: number | null;
}

// ── Benford Analysis ──
export interface BenfordDist { observed: number; expected: number; }
export interface BenfordResult {
  score: number;
  chi2: number | null;
  mad: number | null;
  detail: string;
  dist: Record<string, BenfordDist>;
  n: number;
  flags: string[];
}

// ── Fraud Detection ──
export interface FraudFlag { icon: "ok" | "warn" | "err"; msg: string; }
export interface FraudResult {
  score: number;
  flags: FraudFlag[];
  ocf_quality: number | null;
  receivables_days: number | null;
  inventory_days: number | null;
}

// ── Compliance ──
export interface ComplianceResult {
  score: number;
  flags: FraudFlag[];
  exchange: string;
  currency: string;
}

// ── Integrity ──
export interface IntegrityTotal { score: number; grade: string; color: string; }
export interface IntegrityData {
  total: IntegrityTotal;
  benford: BenfordResult;
  fraud: FraudResult;
  compliance: ComplianceResult;
}

// ── Valuation ──
export interface ValuationMethod {
  method: string;
  fair_value?: number;
  error?: string;
  [key: string]: unknown;
}

export interface ValuationData {
  dcf: ValuationMethod;
  pe: ValuationMethod;
  pb: ValuationMethod;
  ev_ebitda: ValuationMethod;
  ddm: ValuationMethod;
  graham: ValuationMethod;
  peg: ValuationMethod;
  ncav: ValuationMethod;
}

// ── Intrinsic Value ──
export interface IntrinsicValueMethod { method: string; fair_value: number; }
export interface IntrinsicValue {
  composite_fair_value: number | null;
  current_price: number | null;
  upside_pct: number | null;
  verdict: string;
  methods: IntrinsicValueMethod[];
}

// ── Investability ──
export interface InvestabilityComponent { score: number; weight: number; }
export interface InvestabilityData {
  score: number;
  grade: string;
  recommendation: string;
  components: Record<string, InvestabilityComponent>;
  intrinsic_value: IntrinsicValue;
}

// ── Risk Normalized ──
export interface RiskNormalized {
  overall: number;
  market_risk: number;
  financial_risk: number;
  operational_risk: number;
  liquidity_risk: number;
  valuation_risk: number;
  details: string[];
}

// ── Full Analysis Response ──
export interface AnalysisResponse {
  symbol: string;
  name: string;
  quote_type: string;
  price: PriceData;
  company: CompanyInfo;
  financials: FinancialData;
  integrity: IntegrityData;
  valuation: ValuationData;
  investability: InvestabilityData;
  risk_normalized: RiskNormalized;
  macro: Record<string, string[]>;
  options_dates: string[];
}

// ── Derivatives ──
export interface GreeksData {
  delta_call: number;
  delta_put: number;
  gamma: number;
  theta_call: number;
  theta_put: number;
  vega: number;
}

export interface OptionAnalysis {
  strike: number;
  expiry: string;
  call_market: number;
  call_theoretical: number;
  call_mispricing: number | null;
  put_market: number;
  put_theoretical: number;
  put_mispricing: number | null;
  iv: number;
  greeks: GreeksData;
}

export interface ArbitrageOpportunity {
  type: string;
  strike: number;
  expiry: string;
  call_price: number;
  put_price: number;
  deviation: number;
  deviation_pct: number;
  strategy: string;
}

export interface DerivativesResponse {
  symbol: string;
  spot_price: number;
  options_dates: string[];
  options_analysis: OptionAnalysis[];
  arbitrage_opportunities: ArbitrageOpportunity[];
  basis_arbitrage: {
    future_price: number;
    index_price: number;
    basis: number;
    basis_pct: number;
    arbitrage: boolean;
    strategy: string;
  } | null;
  summary: {
    total_options_analyzed: number;
    arbitrage_count: number;
    has_basis_arbitrage: boolean;
  };
}

// ── Weather ──
export interface WeatherStats {
  avg_temp: number;
  avg_max: number;
  avg_min: number;
  temp_volatility: number;
  total_precipitation_mm: number;
  rain_days: number;
  extreme_heat_days: number;
  frost_days: number;
  data_days: number;
}

export interface WeatherRisk {
  risk_score: number;
  risk_level: string;
  factors: string[];
}

export interface WeatherRegion {
  region: string;
  lat: number;
  lon: number;
  status: string;
  stats: WeatherStats;
  risk: WeatherRisk;
}

export interface WeatherResponse {
  symbol: string;
  supported: boolean;
  message?: string;
  category?: string;
  regions?: WeatherRegion[];
  overall_weather_risk?: number;
  risk_level?: string;
  impact_factors?: Record<string, string>;
}

// ── Prompt Types ──
export interface PromptTemplate {
  id: string;
  name: string;
  content: string;
  created_at: string;
}

// ── Vote Types ──
export interface VoteData {
  symbol: string;
  count: number;
  average: number | null;
  votes: number[];
}
