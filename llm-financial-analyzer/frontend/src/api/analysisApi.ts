import axios from "axios";

export const api = axios.create({ baseURL: "" });

export async function fetchAnalysis(
  symbol: string,
  params?: { dcf_growth?: number; dcf_terminal?: number; dcf_discount?: number; dcf_years?: number }
) {
  const { data } = await api.get(`/api/analysis/${encodeURIComponent(symbol)}`, { params });
  return data;
}