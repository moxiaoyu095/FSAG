import { api } from "./analysisApi";

export async function getVotes(symbol: string) {
  const { data } = await api.get(`/api/vote/${encodeURIComponent(symbol)}`);
  return data;
}

export async function submitVote(symbol: string, score: number) {
  const { data } = await api.post("/api/vote", { symbol, score });
  return data;
}