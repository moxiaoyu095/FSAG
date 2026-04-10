import { useState } from "react";
import { getVotes, submitVote } from "../api/voteApi";

export function useVote(symbol: string) {
  const [data, setData] = useState<{ average: number; count: number } | null>(null);
  const load = async () => { const r = await getVotes(symbol); setData(r); };
  const vote = async (score: number) => { await submitVote(symbol, score); await load(); };
  return { data, load, vote };
}