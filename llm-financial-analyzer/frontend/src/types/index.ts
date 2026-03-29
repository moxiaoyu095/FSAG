//  LLM Provider Types 

export type LLMProvider =
  | "openai"
  | "anthropic"
  | "gemini"
  | "qwen"
  | "deepseek"
  | "zhipu"
  | "ernie";

export type Sentiment = "bullish" | "neutral" | "bearish";

//  Provider display metadata 

export interface ProviderMeta {
  label: string;
  description: string;
  region: "global" | "china";
}

export const PROVIDER_META: Record<LLMProvider, ProviderMeta> = {
  openai:    { label: "OpenAI GPT",         description: "GPT-4o 等旗舰模型",          region: "global" },
  anthropic: { label: "Anthropic Claude",   description: "Claude 3.5 Sonnet 等",      region: "global" },
  gemini:    { label: "Google Gemini",      description: "Gemini 1.5 Pro 等",         region: "global" },
  qwen:      { label: "通义千问",            description: "阿里云 qwen-max 等",         region: "china"  },
  deepseek:  { label: "DeepSeek",           description: "DeepSeek-V3 / R1",          region: "china"  },
  zhipu:     { label: "智谱 GLM",           description: "GLM-4-Plus 等",             region: "china"  },
  ernie:     { label: "文心一言",            description: "ERNIE 4.0 等百度模型",       region: "china"  },
};

//  Analysis Types 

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

export interface AnalysisResult {
  analysis_id: string;
  status: "processing" | "completed" | "failed";
  results: Partial<Record<LLMProvider, ModelResult>>;
  aggregated_conclusion: AggregatedConclusion | null;
  created_at: string;
}

export interface AnalysisRequest {
  report_text: string;
  models: LLMProvider[];
  prompt_template_id?: string | null;
}

//  Prompt Types 

export interface PromptTemplate {
  id: string;
  name: string;
  content: string;
  created_at: string;
}

//  Vote Types 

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

//  Auth Types 

export interface AuthToken {
  access_token: string;
  token_type: string;
}

export interface User {
  id: string;
  username: string;
  email: string;
}