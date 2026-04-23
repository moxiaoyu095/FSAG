import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";

import Header from "../components/common/Header";
import { fetchAnalysis } from "../api/analysisApi";
import type { RootState } from "../store";
import { setData, setError, setLoading } from "../store/analysisSlice";

const QUICK = [
  "AAPL",
  "MSFT",
  "TSLA",
  "SPY",
  "^GSPC",
  "GC=F",
  "CL=F",
  "BTC-USD",
  "ETH-USD",
  "EURUSD=X",
];

function FeatureCard({ title, description }: { title: string; description: string }) {
  return (
    <div className="bg-apple-gray-50 dark:bg-apple-gray-900 border border-apple-gray-200 dark:border-apple-gray-800 rounded-apple-lg p-6 min-h-[170px] shadow-apple">
      <div className="font-bold text-lg mb-4 gradient-text dark:gradient-text-dark">{title}</div>
      <div className="text-apple-gray-600 dark:text-apple-gray-400 line-height-relaxed">{description}</div>
    </div>
  );
}

interface DashboardPageProps {
  darkMode: boolean;
  toggleDarkMode: () => void;
}

export default function DashboardPage({ darkMode, toggleDarkMode }: DashboardPageProps) {
  const [input, setInput] = useState("");
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { loading, error, history } = useSelector((state: RootState) => state.analysis);
  const demoMode = searchParams.get("demo") === "1";

  const run = async (raw: string, forceDemo = demoMode) => {
    const symbol = raw.trim().toUpperCase();
    if (!symbol) {
      return;
    }

    dispatch(setLoading(true));
    try {
      const data = await fetchAnalysis(symbol, {
        include_llm_summary: true,
        demo_mode: forceDemo,
      });
      dispatch(setData(data));
      navigate(forceDemo ? `/analysis/${symbol}?demo=1` : `/analysis/${symbol}`);
    } catch (err: unknown) {
      const e = err as { response?: { data?: { detail?: string } }; message?: string };
      const message = e?.response?.data?.detail || e?.message || "Query failed";
      dispatch(setError(message));
    }
  };

  return (
    <div className="min-h-screen">
      <Header darkMode={darkMode} toggleDarkMode={toggleDarkMode} />

      <main className="max-w-7xl mx-auto px-6 py-8">
        <section className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch">
          <div className="lg:col-span-2 bg-white border border-apple-gray-200 dark:border-apple-gray-800 rounded-apple-lg p-7 shadow-apple-lg">
            <div className="text-xs uppercase tracking-wider mb-3 gradient-text dark:gradient-text-dark">
              Investability Scoring Engine
            </div>
            <h1 className="text-3xl lg:text-4xl font-bold mb-4 gradient-text dark:gradient-text-dark">
              从公开市场数据里，量化一个标的值不值得投。
            </h1>
            <p className="text-apple-gray-600 dark:text-apple-gray-400 text-lg mb-6 max-w-2xl">
              当前版本把“可投资性”拆成估值偏差、财务安全、质量、市场状态、宏观压力和期权套利信号。
              股票优先输出内在价值和财报风险，其他资产先输出战术性评分和交易结构提示。
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {[
                "股票: DCF / PE / PB / EV/EBITDA / Graham",
                "财报质量: 现金流、杠杆、Beneish、营运指标",
                "期权: Put-Call Parity 套利扫描",
                "商品/加密: 市场状态 + 宏观压力打分",
              ].map((item) => (
                <div
                  key={item}
                  className="bg-apple-gray-50/50 dark:bg-apple-gray-900/50 border border-apple-gray-200 dark:border-apple-gray-800 rounded-apple p-4 text-apple-gray-900 dark:text-apple-gray-100"
                >
                  {item}
                </div>
              ))}
            </div>
          </div>

          <div className="bg-apple-gray-50 dark:bg-apple-gray-900 border border-apple-gray-200 dark:border-apple-gray-800 rounded-apple-lg p-6 flex flex-col gap-4">
            <div>
              <div className="text-apple-blue font-bold text-lg">立即分析</div>
              <div className="text-apple-gray-600 dark:text-apple-gray-400 mt-2 line-height-relaxed">
                支持股票、指数、ETF、期货、外汇和主流加密货币代码。
              </div>
            </div>

            <label className="flex items-center justify-between gap-3 border border-apple-gray-200 dark:border-apple-gray-800 bg-apple-gray-50/50 dark:bg-apple-gray-900/50 rounded-apple p-4 cursor-pointer">
              <div>
                <div className="text-apple-gray-900 dark:text-apple-gray-100 font-bold">Synthetic Demo Data</div>
                <div className="text-apple-gray-600 dark:text-apple-gray-400 mt-1 text-sm">
                  Not live market data. Only for UI presentation and fixed sample symbols.
                </div>
              </div>
              <input
                type="checkbox"
                checked={demoMode}
                onChange={(event) => {
                  const next = new URLSearchParams(searchParams);
                  if (event.target.checked) {
                    next.set("demo", "1");
                  } else {
                    next.delete("demo");
                  }
                  setSearchParams(next);
                }}
                className="w-5 h-5 accent-apple-blue"
              />
            </label>

            <div className="flex gap-3">
              <input
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={(event) => event.key === "Enter" && run(input)}
                placeholder="输入标的代码，例如 AAPL / GC=F / BTC-USD"
                className="flex-1 bg-apple-gray-100 dark:bg-apple-gray-800 text-apple-gray-900 dark:text-apple-gray-100 border border-apple-gray-200 dark:border-apple-gray-700 rounded-apple px-4 py-3 outline-none focus:ring-2 focus:ring-apple-blue/50"
              />
              <button
                onClick={() => run(input)}
                disabled={loading}
                className={`rounded-apple px-5 font-bold text-apple-gray-950 transition-colors ${loading ? "bg-apple-gray-300 dark:bg-apple-gray-700 cursor-wait" : "bg-apple-yellow hover:bg-apple-yellow/90 cursor-pointer"}`}
              >
                {loading ? "分析中" : "开始"}
              </button>
            </div>

            <div className="flex flex-wrap gap-2">
              {QUICK.map((symbol) => (
                <button
                  key={symbol}
                  onClick={() => {
                    setInput(symbol);
                    run(symbol);
                  }}
                  className="bg-apple-gray-100 dark:bg-apple-gray-800 text-apple-blue border border-apple-gray-200 dark:border-apple-gray-700 rounded-full px-3 py-2 text-sm cursor-pointer hover:bg-apple-gray-200 dark:hover:bg-apple-gray-700 transition-colors"
                >
                  {symbol}
                </button>
              ))}
            </div>

            {error && (
              <div className="bg-apple-red/10 border border-apple-red/30 rounded-apple p-4 text-apple-red">
                {error}
              </div>
            )}

            <div className="mt-auto bg-gradient-to-b from-apple-blue/5 to-transparent border border-apple-gray-200 dark:border-apple-gray-800 rounded-apple p-4">
              <div className="text-apple-gray-900 dark:text-apple-gray-100 font-bold">最近查询</div>
              <div className="mt-3 flex flex-wrap gap-2">
                {history.length > 0 ? (
                  history.map((symbol) => (
                    <button
                      key={symbol}
                      onClick={() => run(symbol)}
                      className="bg-apple-gray-100 dark:bg-apple-gray-800 text-apple-gray-900 dark:text-apple-gray-100 border border-apple-gray-200 dark:border-apple-gray-700 rounded-full px-3 py-2 text-sm cursor-pointer hover:bg-apple-gray-200 dark:hover:bg-apple-gray-700 transition-colors"
                    >
                      {symbol}
                    </button>
                  ))
                ) : (
                  <span className="text-apple-gray-500 dark:text-apple-gray-500">还没有查询记录。</span>
                )}
              </div>
            </div>

            <div className="text-apple-gray-500 dark:text-apple-gray-500 text-xs line-height-relaxed">
              {demoMode
                ? "Demo mode is on. Data is synthetic, not real. Supported samples: AAPL, MSFT, TSLA, SPY, ^GSPC, GC=F, CL=F, BTC-USD, ETH-USD, EURUSD=X."
                : "Live mode is on. Only real upstream data will be used. If Yahoo Finance is unavailable, the API will return an error instead of fake results."}
            </div>

            <div className="text-apple-gray-500 dark:text-apple-gray-500 text-xs line-height-relaxed hidden">
              开发提示: 如果 Yahoo Finance 当前限流，`AAPL`、`BTC-USD`、`GC=F` 会自动切到 demo fallback，方便你先体验界面和交互。
            </div>
          </div>
        </section>

        <section className="mt-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <FeatureCard
            title="价值曲线对比"
            description="把历史股价和由财务报表导出的内在价值曲线放在同一张图里，直接看估值偏差。"
          />
          <FeatureCard
            title="财报风险筛查"
            description="现金流质量、杠杆、营运资本、Beneish M-Score 和关键红旗信号一起看，避免单指标误伤。"
          />
          <FeatureCard
            title="期权套利提示"
            description="扫描最近到期合约的 Put-Call Parity 偏离，提示潜在 conversion / reverse conversion 机会。"
          />
          <FeatureCard
            title="国产大模型解释"
            description="Qwen 作为解释层，总结机会、风险和适合的投资风格，但不替代底层量化打分。"
          />
        </section>
      </main>
    </div>
  );
}
