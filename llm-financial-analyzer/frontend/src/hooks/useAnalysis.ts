import { useDispatch, useSelector } from "react-redux";
import { fetchAnalysis } from "../api/analysisApi";
import { setLoading, setData, setError } from "../store/analysisSlice";
import type { RootState } from "../store";

export function useAnalysis() {
  const dispatch = useDispatch();
  const state = useSelector((s: RootState) => s.analysis);
  const run = async (symbol: string) => {
    dispatch(setLoading(true));
    try {
      const d = await fetchAnalysis(symbol);
      dispatch(setData(d));
    } catch (e: unknown) {
      dispatch(setError((e as { message?: string })?.message || "Error"));
    }
  };
  return { ...state, run };
}