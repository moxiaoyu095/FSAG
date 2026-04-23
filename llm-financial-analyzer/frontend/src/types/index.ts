/* ================================================================
 *  FSAG Investability Lab — Canonical TypeScript Type Definitions
 *
 *  Every interface here mirrors a real backend payload or DB row.
 *  "Record<string, any>" is banned — use these instead.
 * ================================================================ */

// ─── LLM Providers ──────────────────────────────────────────────

export type LLMProvider =
  | "openai"
  | "anthropic"
  | "gemini"
  | "qwen"
  | "deepseek"
  | "zhipu"
  | "ernie";

export type Sentiment = "bullish" | "neutral" | "bearish";

export interface ProviderMeta {
  label: string;
  description: string;
  region: "global" | "china";
}

export const PROVIDER_META: Record<LLMProvider, ProviderMeta> = {
  openai:    { label: "OpenAI GPT",       description: "GPT-4o 等旗舰模型",      region: "global" },
  anthropic: { label: "Anthropic Claude", description: "Claude 3.5 Sonnet 等",    region: "global" },
  gemini:    { label: "Google Gemini",    description: "Gemini 1.5 Pro 等",       region: "global" },
  qwen:      { label: "通义千问",          description: "阿里云 qwen-max 等",      region: "china"  },
  deepseek:  { label: "DeepSeek",         description: "DeepSeek-V3 / R1",       region: "china"  },
  zhipu:     { label: "智谱 GLM",         description: "GLM-4-Plus 等",           region: "china"  },
  ernie:     { label: "文心一言",          description: "ERNIE 4.0 等百度模型",     region: "china"  },
};

// ─── Multi-model LLM Aggregation ────────────────────────────────

export interface ModelResult {
  summary: string;
  sentiment: Sentiment;
  confidence: number;
  model: string;
  provider: LLMProvider;
}

export interface AggregatedConclusion {
  majority_sentiment: Sentiment;
  agreement_rate: number;
  final_summary: string;
  participating_models: LLMProvider[];
}

export interface LLMAnalysisResult {
  analysis_id: string;
  status: "processing" | "completed" | "failed";
  results: Partial<Record<LLMProvider, ModelResult>>;
  aggregated_conclusion: AggregatedConclusion | null;
  created_at: string;
}

export interface LLMAnalysisRequest {
  report_text: string;
  models: LLMProvider[];
  prompt_template_id?: string | null;
}

// ─── Qwen Single-model Explanation (used by analysis endpoint) ──

export type LlmExplanationStatus = "completed" | "disabled" | "error";

export interface LlmExplanation {
  status: LlmExplanationStatus;
  provider: "qwen";
  model: string | null;
  summary: string | null;
  error: string | null;
}

// ─── SSE Streaming ──────────────────────────────────────────────

export type SSEEventType = "token" | "done" | "error";

export interface SSEEvent {
  type: SSEEventType;
  content: string;
}

// ─── Investment Analysis (main /api/analysis/{symbol} response) ─

export type AssetClass = "equity" | "index" | "crypto" | "forex" | "future" | "option" | "bond";
export type QuoteType = "EQUITY" | "ETF" | "MUTUALFUND" | "INDEX" | "CRYPTOCURRENCY" | "CURRENCY" | "FOREX" | "FUTURE" | "OPTION" | "BOND";
export type RiskSeverity = "high" | "moderate" | "low";
export type InvestabilityRating = "High conviction" | "Strong candidate" | "Watchlist" | "Speculative" | "Avoid" | string;
export type MarketRegime = "bull" | "bear" | "sideways" | "recovery" | string;

export interface Investability {
  score: number;
  rating: InvestabilityRating;
  thesis: string;
}

export interface AnalysisScores {
  valuation: number;
  quality: number;
  financial_safety: number;
  market: number;
  macro: number;
  arbitrage: number;
  confidence: number;
}

export interface Snapshot {
  sector: string | null;
  industry: string | null;
  country: string | null;
  website: string | null;
  employees: number | null;
  summary: string | null;
}

export interface ReturnsPct {
  "1m": number | null;
  "3m": number | null;
  "6m": number | null;
  "1y": number | null;
}

export interface PriceCurvePoint {
  [key: string]: number | string | null | undefined;
  date: string;
  price: number;
}

export interface MarketData {
  current: number | null;
  change_pct: number | null;
  currency: string;
  open: number | null;
  high: number | null;
  low: number | null;
  previous_close: number | null;
  week52_high: number | null;
  week52_low: number | null;
  regime: MarketRegime;
  annualized_volatility_pct: number | null;
  max_drawdown_pct: number | null;
  ma50: number | null;
  ma200: number | null;
  price_curve: PriceCurvePoint[];
  returns_pct: ReturnsPct;
}

export interface ValuationBands {
  bear: number | null;
  base: number | null;
  bull: number | null;
}

export interface ValuationMethod {
  key: string;
  label: string;
  detail: string;
  fair_value: number | null;
  weight?: number;
}

export interface ComparisonCurvePoint {
  [key: string]: number | string | null | undefined;
  date: string;
  market_price: number | null;
  intrinsic_value: number | null;
  bear_value: number | null;
  bull_value: number | null;
}

export interface Valuation {
  score: number;
  blended_fair_value: number | null;
  valuation_gap_pct: number | null;
  bands: ValuationBands;
  comparison_curve: ComparisonCurvePoint[];
  methods: ValuationMethod[];
}

export interface CashFlows {
  operating_cashflow: number | null;
  investing_cashflow: number | null;
  financing_cashflow: number | null;
  capital_expenditure: number | null;
  free_cashflow: number | null;
}

export interface FundamentalRatio {
  label: string;
  value: number | null;
  suffix?: string;
}

export interface Fundamentals {
  cash_flows: CashFlows;
  ratios: FundamentalRatio[];
}

export interface RiskSignal {
  title: string;
  detail: string;
  category: string;
  severity: RiskSeverity;
}

export interface FinancialRisk {
  score: number;
  level: string;
  signals: RiskSignal[];
}

export interface MacroPressure {
  factor: string;
  pressure: number;
  note: string;
}

export interface MacroData {
  score: number;
  pressures: MacroPressure[];
}

export interface ArbitrageOpportunity {
  strategy: string;
  expiry: string;
  strike: number;
  gap_pct_of_spot: number;
  liquidity_proxy: string;
}

export interface ArbitrageData {
  score: number;
  note: string | null;
  opportunities: ArbitrageOpportunity[];
}

export interface DataConfidence {
  score: number;
  detail: string;
}

export interface AnalysisMeta {
  data_source?: "demo_fallback" | "live";
  demo_mode?: boolean;
  reason?: string;
}

/** The full payload returned by GET /api/analysis/{symbol}. */
export interface SymbolAnalysis {
  symbol: string;
  name: string;
  asset_class: AssetClass;
  quote_type: QuoteType;
  exchange: string | null;
  currency: string | null;
  snapshot: Snapshot;
  market: MarketData;
  scores: AnalysisScores;
  investability: Investability;
  valuation: Valuation;
  fundamentals: Fundamentals;
  financial_risk: FinancialRisk;
  macro: MacroData;
  arbitrage: ArbitrageData;
  data_confidence: DataConfidence;
  options: string[];
  llm_explanation: LlmExplanation;
  meta?: AnalysisMeta;
}

// ─── Prompt Templates ───────────────────────────────────────────

export interface PromptTemplate {
  id: string;
  name: string;
  content: string;
  created_at: string;
}

// ─── Votes ──────────────────────────────────────────────────────

export interface VoteResponse {
  symbol: string;
  count: number;
  average: number | null;
  votes: number[];
}

export interface VotePayload {
  analysis_id: string;
  provider: LLMProvider;
  sentiment: Sentiment;
}

export interface VoteSummary {
  analysis_id: string;
  votes: Partial<Record<LLMProvider, Sentiment>>;
  tally: Record<Sentiment, number>;
}

// ─── Auth ────────────────────────────────────────────────────────

export interface AuthToken {
  access_token: string;
  token_type: string;
}

export interface AuthRegisterResponse extends AuthToken {
  message: string;
  verify_code_dev?: string;
}

export interface User {
  id: string;
  username: string;
  email: string;
  email_verified: boolean;
}

export interface VerifyEmailRequest {
  username: string;
  code: string;
}

export interface RequestResetRequest {
  email: string;
}

export interface ResetPasswordRequest {
  email: string;
  code: string;
  new_password: string;
}

export interface AuthMessage {
  message: string;
  verify_code_dev?: string;
  reset_code_dev?: string;
}

export interface EncryptedEnvelope {
  client_public_key: string;
  ciphertext: string;
  nonce: string;
}

// ─── News Feed ──────────────────────────────────────────────────

export type NewsLevel = "red" | "orange" | "normal";

export interface NewsItem {
  id: string;
  source: string;
  source_name: string;
  title: string;
  content: string;
  tags: string[];
  level: NewsLevel;
  timestamp: number;
  url: string;
  interpretation?: NewsInterpretation;
}

export interface NewsInterpretation {
  status: "completed" | "disabled" | "error";
  interpretation: string | null;
  model?: string | null;
  error?: string | null;
}

export interface NewsFeedResponse {
  items: NewsItem[];
  count: number;
}