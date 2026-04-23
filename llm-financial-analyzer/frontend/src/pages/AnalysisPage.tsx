import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";

import { fetchAnalysis } from "../api/analysisApi";
import { useStreamingText } from "../hooks/useStreamingText";
import SummaryCard from "../components/analysis/SummaryCard";
import AnalysisResult from "../components/analysis/AnalysisResult";
import ErrorBoundary from "../components/common/ErrorBoundary";
import Header from "../components/common/Header";
import type { RootState } from "../store";
import { setData, setError, setLoading } from "../store/analysisSlice";

const TABS = ["Overview", "Valuation", "Risk", "Market", "Raw"] as const;
type Tab = (typeof TABS)[number];

interface AnalysisPageProps {
  darkMode: boolean;
  toggleDarkMode: () => void;
}

export default function AnalysisPage({ darkMode, toggleDarkMode }: AnalysisPageProps) {
  const { symbol } = useParams<{ symbol: string }>();
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { data, loading, error } = useSelector((state: RootState) => state.analysis);
  const demoMode = searchParams.get("demo") === "1";
  const cachedDemoMode = Boolean(data?.meta?.demo_mode);
  const initialTab = (searchParams.get("tab") || "overview").toLowerCase();
  const selected = TABS.find((item) => item.toLowerCase() === initialTab) || "Overview";
  const [tab, setTab] = useState<Tab>(selected);

  const [overrideWacc, setOverrideWacc] = useState<number | undefined>();
  const [overrideGrowthRate, setOverrideGrowthRate] = useState<number | undefined>();

  const handleApplyWhatIf = async () => {
    if (!symbol) return;
    dispatch(setLoading(true));
    try {
      const response = await fetchAnalysis(symbol, {
        include_llm_summary: false,
        demo_mode: demoMode,
        override_wacc: overrideWacc,
        override_growth_rate: overrideGrowthRate,
      });
      dispatch(setData(response));
    } catch (err: unknown) {
      const e = err as { response?: { data?: { detail?: string } }; message?: string };
      const message = e?.response?.data?.detail || e?.message || "Analysis failed";
      dispatch(setError(message));
    }
  };

  // Streaming LLM explanation
  const stream = useStreamingText(data);

  useEffect(() => {
    const queryTab = (searchParams.get("tab") || "overview").toLowerCase();
    const next = TABS.find((item) => item.toLowerCase() === queryTab) || "Overview";
    if (next !== tab) {
      setTab(next);
    }
  }, [searchParams, tab]);

  useEffect(() => {
    if (!symbol) {
      navigate(demoMode ? "/?demo=1" : "/");
      return;
    }
    if (data?.symbol === symbol && cachedDemoMode === demoMode) {
      return;
    }

    void (async () => {
      dispatch(setLoading(true));
      try {
        // Phase 1: Fetch analysis WITHOUT LLM (fast)
        const response = await fetchAnalysis(symbol, {
          include_llm_summary: false,
          demo_mode: demoMode,
        });
        dispatch(setData(response));
      } catch (err: unknown) {
        const e = err as { response?: { data?: { detail?: string } }; message?: string };
        const message = e?.response?.data?.detail || e?.message || "Analysis failed";
        dispatch(setError(message));
      }
    })();
  }, [symbol, data?.symbol, cachedDemoMode, demoMode, dispatch, navigate]);

  // Phase 2: Auto-start streaming once analysis data arrives
  useEffect(() => {
    if (data && data.symbol === symbol && !stream.streaming && !stream.done) {
      stream.start();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data, symbol]);

  return (
    <div className="min-h-screen">
      <Header darkMode={darkMode} toggleDarkMode={toggleDarkMode} />

      <main className="max-w-7xl mx-auto px-6 py-7">
        <div className="flex flex-wrap justify-between gap-4 items-center mb-6">
          <Link
            to={demoMode ? "/?demo=1" : "/"}
            className="inline-flex items-center gap-2 text-apple-gray-600 dark:text-apple-gray-400 border border-apple-gray-200 dark:border-apple-gray-800 rounded-full px-4 py-2 hover:bg-apple-gray-100 dark:hover:bg-apple-gray-800 transition-colors"
          >
            ← Back to dashboard
          </Link>
          {symbol && (
            <span className="text-apple-gray-500 dark:text-apple-gray-500">
              Analysis target: {symbol}
              {demoMode ? " / demo mode" : ""}
            </span>
          )}
        </div>

        {loading && (
          <div className="min-h-[260px] flex items-center justify-center rounded-apple-lg border border-apple-gray-200 dark:border-apple-gray-800 bg-apple-gray-50 dark:bg-apple-gray-900 text-apple-blue text-lg">
            Running investability analysis...
          </div>
        )}

        {error && !loading && (
          <div className="rounded-apple-lg border border-apple-red/30 bg-apple-red/10 p-5 text-apple-red">
            {error}
          </div>
        )}

        {data && data.symbol === symbol && !loading && (
          <div className="grid gap-6">
            {data.meta?.data_source === "demo_fallback" && (
              <div className="rounded-apple border border-apple-yellow/30 bg-apple-yellow/10 p-4 text-apple-yellow leading-relaxed">
                {data.meta?.demo_mode
                  ? "You are viewing synthetic demo data, not real market or financial data."
                  : "Live upstream data was unavailable, so this result is using demo fallback data."}
              </div>
            )}
            <ErrorBoundary name="Summary">
              <SummaryCard data={data} />
            </ErrorBoundary>

            <div className="rounded-apple border border-apple-gray-200 dark:border-apple-gray-800 bg-apple-gray-50 dark:bg-apple-gray-900 p-5 flex flex-wrap gap-5 items-end mt-[-10px]">
              <div className="flex-1 min-w-[200px]">
                <label className="block text-apple-gray-500 dark:text-apple-gray-500 mb-2 text-sm font-medium">
                  WACC Override {overrideWacc !== undefined ? `(${(overrideWacc * 100).toFixed(1)}%)` : "(Auto)"}
                </label>
                <input
                  type="number"
                  step="0.01"
                  placeholder="e.g. 0.10 for 10%"
                  value={overrideWacc !== undefined ? overrideWacc : ""}
                  onChange={(e) => {
                    const val = parseFloat(e.target.value);
                    setOverrideWacc(isNaN(val) ? undefined : val);
                  }}
                  className="w-full px-4 py-3 rounded-apple border border-apple-gray-200 dark:border-apple-gray-700 bg-transparent text-apple-gray-900 dark:text-apple-gray-100 outline-none focus:ring-2 focus:ring-apple-blue/50"
                />
              </div>

              <div className="flex-1 min-w-[200px]">
                <label className="block text-apple-gray-500 dark:text-apple-gray-500 mb-2 text-sm font-medium">
                  Terminal Growth Override {overrideGrowthRate !== undefined ? `(${(overrideGrowthRate * 100).toFixed(1)}%)` : "(Auto)"}
                </label>
                <input
                  type="number"
                  step="0.005"
                  placeholder="e.g. 0.02 for 2%"
                  value={overrideGrowthRate !== undefined ? overrideGrowthRate : ""}
                  onChange={(e) => {
                    const val = parseFloat(e.target.value);
                    setOverrideGrowthRate(isNaN(val) ? undefined : val);
                  }}
                  className="w-full px-4 py-3 rounded-apple border border-apple-gray-200 dark:border-apple-gray-700 bg-transparent text-apple-gray-900 dark:text-apple-gray-100 outline-none focus:ring-2 focus:ring-apple-blue/50"
                />
              </div>

              <button
                onClick={handleApplyWhatIf}
                className="bg-apple-blue text-white border-none rounded-apple px-6 py-2 font-semibold cursor-pointer h-10 flex items-center justify-center transition-colors hover:bg-apple-blue/90"
              >
                Apply What-If
              </button>
            </div>

            <div className="flex flex-wrap gap-2 p-2 rounded-apple border border-apple-gray-200 dark:border-apple-gray-800 bg-apple-gray-50 dark:bg-apple-gray-900">
              {TABS.map((item) => {
                const active = item === tab;
                return (
                  <button
                    key={item}
                    onClick={() => {
                      setTab(item);
                      const next = new URLSearchParams(searchParams);
                      next.set("tab", item.toLowerCase());
                      if (demoMode) {
                        next.set("demo", "1");
                      } else {
                        next.delete("demo");
                      }
                      setSearchParams(next);
                    }}
                    className={`rounded-full px-4 py-2.5 cursor-pointer font-medium transition-colors ${active ? "bg-apple-blue/10 text-apple-blue font-bold" : "text-apple-gray-500 dark:text-apple-gray-400 hover:text-apple-gray-900 dark:hover:text-apple-gray-100"}`}
                  >
                    {item}
                  </button>
                );
              })}
            </div>

            <ErrorBoundary name="Analysis">
              <AnalysisResult data={data} tab={tab} streamingLlm={stream} />
            </ErrorBoundary>
          </div>
        )}
      </main>
    </div>
  );
}
