import { api } from "./analysisApi";
import type { VoteResponse } from "../types";

export async function getVotes(symbol: string): Promise<VoteResponse> {
  const { data } = await api.get<VoteResponse>(`/api/vote/${encodeURIComponent(symbol)}`);
  return data;
}

export async function submitVote(symbol: string, score: number): Promise<VoteResponse> {
  const { data } = await api.post<VoteResponse>("/api/vote", { symbol, score });
  return data;
}