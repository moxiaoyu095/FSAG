import axios from "axios";
import type { AnalysisResponse, DerivativesResponse, WeatherResponse } from "../types";

export const api = axios.create({ baseURL: "" });

export async function fetchAnalysis(
  symbol: string,
  params?: { dcf_growth?: number; dcf_terminal?: number; dcf_discount?: number; dcf_years?: number }
): Promise<AnalysisResponse> {
  const { data } = await api.get(`/api/analysis/${encodeURIComponent(symbol)}`, { params });
  return data;
}

export async function fetchDerivatives(
  symbol: string,
  riskFreeRate?: number
): Promise<DerivativesResponse> {
  const { data } = await api.get(`/api/derivatives/${encodeURIComponent(symbol)}`, {
    params: riskFreeRate != null ? { risk_free_rate: riskFreeRate } : undefined,
  });
  return data;
}

export async function fetchWeather(symbol: string): Promise<WeatherResponse> {
  const { data } = await api.get(`/api/weather/${encodeURIComponent(symbol)}`);
  return data;
}
