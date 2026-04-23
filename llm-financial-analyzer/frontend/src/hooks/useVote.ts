import { useState } from "react";
import { getVotes, submitVote } from "../api/voteApi";
import type { VoteResponse } from "../types";

export function useVote(symbol: string) {
  const [data, setData] = useState<VoteResponse | null>(null);
  const load = async (): Promise<void> => { const r = await getVotes(symbol); setData(r); };
  const vote = async (score: number): Promise<void> => { await submitVote(symbol, score); await load(); };
  return { data, load, vote };
}