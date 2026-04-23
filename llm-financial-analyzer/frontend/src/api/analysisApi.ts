import axios from "axios";
import type {
  SymbolAnalysis,
  SSEEvent,
  Investability,
  AnalysisScores,
  Valuation,
  RiskSignal,
  MarketData,
} from "../types";

export const api = axios.create({ baseURL: "" });

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("auth_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export async function fetchAnalysis(
  symbol: string,
  params?: { 
    include_llm_summary?: boolean; 
    demo_mode?: boolean;
    override_wacc?: number;
    override_growth_rate?: number;
  }
): Promise<SymbolAnalysis> {
  const { data } = await api.get<SymbolAnalysis>(`/api/analysis/${encodeURIComponent(symbol)}`, { params });
  return data;
}

/* ---------- Streaming LLM explanation via SSE ---------- */

export type { SSEEvent };

/**
 * Build the summary payload string from analysis data,
 * mirroring backend `_build_summary_payload()`.
 */
export function buildSummaryPayload(data: SymbolAnalysis): string {
  const investability: Investability = data.investability;
  const scores: AnalysisScores = data.scores;
  const valuation: Valuation = data.valuation;
  const market: MarketData = data.market;
  const riskSignals: RiskSignal[] = (data.financial_risk?.signals ?? []).slice(0, 4);
  const lines: string[] = [
    `标的: ${data.symbol} / ${data.name}`,
    `资产类型: ${data.asset_class}`,
    `可投资性总分: ${investability.score}`,
    `评级: ${investability.rating}`,
    `估值分: ${scores.valuation}, 质量分: ${scores.quality}, 财务安全分: ${scores.financial_safety}, 市场分: ${scores.market}, 宏观分: ${scores.macro}`,
    `当前价格: ${market.current}`,
  ];
  if (valuation.blended_fair_value != null) {
    lines.push(`综合内在价值: ${valuation.blended_fair_value}, 估值偏差: ${valuation.valuation_gap_pct}%`);
  }
  if (riskSignals.length > 0) {
    lines.push("关键风险/提示:");
    for (const s of riskSignals) {
      lines.push(`- ${s.title}: ${s.detail}`);
    }
  }
  lines.push(`核心判断: ${investability.thesis}`);
  return lines.join("\n");
}

/**
 * Open an SSE connection to stream the Qwen explanation.
 * Returns an AbortController so the caller can cancel the stream.
 */
export function streamExplanation(
  payload: string,
  onEvent: (event: SSEEvent) => void,
  onError: (err: Error) => void,
): AbortController {
  const controller = new AbortController();
  const token = sessionStorage.getItem("auth_token");

  (async () => {
    try {
      const resp = await fetch("/api/analysis/explain-stream", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ payload }),
        signal: controller.signal,
      });

      if (!resp.ok) {
        throw new Error(`Stream request failed: ${resp.status}`);
      }

      const reader = resp.body?.getReader();
      if (!reader) {
        throw new Error("ReadableStream not supported");
      }

      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        // Parse SSE lines from buffer
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";

        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed.startsWith("data: ")) continue;
          try {
            const event: SSEEvent = JSON.parse(trimmed.slice(6));
            onEvent(event);
          } catch {
            // skip malformed lines
          }
        }
      }

      // Process any remaining buffer
      if (buffer.trim().startsWith("data: ")) {
        try {
          const event: SSEEvent = JSON.parse(buffer.trim().slice(6));
          onEvent(event);
        } catch {
          // skip
        }
      }
    } catch (err: unknown) {
      if ((err as DOMException)?.name === "AbortError") return;
      onError(err instanceof Error ? err : new Error(String(err)));
    }
  })();

  return controller;
}
