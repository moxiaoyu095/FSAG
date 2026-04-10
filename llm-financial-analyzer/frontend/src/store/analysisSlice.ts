import { createSlice, PayloadAction } from "@reduxjs/toolkit";
import type { AnalysisResponse, DerivativesResponse, WeatherResponse } from "../types";

interface AnalysisState {
  data: AnalysisResponse | null;
  derivatives: DerivativesResponse | null;
  weather: WeatherResponse | null;
  loading: boolean;
  error: string | null;
  history: string[];
}

const initialState: AnalysisState = {
  data: null,
  derivatives: null,
  weather: null,
  loading: false,
  error: null,
  history: [],
};

const analysisSlice = createSlice({
  name: "analysis",
  initialState,
  reducers: {
    setLoading(state, action: PayloadAction<boolean>) {
      state.loading = action.payload;
      state.error = null;
    },
    setData(state, action: PayloadAction<AnalysisResponse>) {
      state.data = action.payload;
      state.loading = false;
      state.error = null;
      const sym = action.payload.symbol;
      if (sym && !state.history.includes(sym)) {
        state.history = [sym, ...state.history].slice(0, 20);
      }
    },
    setDerivatives(state, action: PayloadAction<DerivativesResponse>) {
      state.derivatives = action.payload;
    },
    setWeather(state, action: PayloadAction<WeatherResponse>) {
      state.weather = action.payload;
    },
    setError(state, action: PayloadAction<string>) {
      state.error = action.payload;
      state.loading = false;
    },
    clear(state) {
      state.data = null;
      state.derivatives = null;
      state.weather = null;
      state.error = null;
    },
  },
});

export const { setLoading, setData, setDerivatives, setWeather, setError, clear } = analysisSlice.actions;
export default analysisSlice.reducer;
