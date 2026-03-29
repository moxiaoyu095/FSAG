import { createSlice, PayloadAction } from "@reduxjs/toolkit";

interface AnalysisState {
  data: Record<string, unknown> | null;
  loading: boolean;
  error: string | null;
  history: string[];
}

const initialState: AnalysisState = { data: null, loading: false, error: null, history: [] };

const analysisSlice = createSlice({
  name: "analysis",
  initialState,
  reducers: {
    setLoading(state, action: PayloadAction<boolean>) { state.loading = action.payload; state.error = null; },
    setData(state, action: PayloadAction<Record<string, unknown>>) {
      state.data = action.payload;
      state.loading = false;
      state.error = null;
      const sym = (action.payload as { symbol?: string }).symbol as string;
      if (sym && !state.history.includes(sym)) state.history = [sym, ...state.history].slice(0, 20);
    },
    setError(state, action: PayloadAction<string>) { state.error = action.payload; state.loading = false; },
    clear(state) { state.data = null; state.error = null; },
  },
});

export const { setLoading, setData, setError, clear } = analysisSlice.actions;
export default analysisSlice.reducer;