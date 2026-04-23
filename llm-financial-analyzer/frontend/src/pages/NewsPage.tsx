import { useState } from "react";
import Header from "../components/common/Header";
import ErrorBoundary from "../components/common/ErrorBoundary";
import { useNews } from "../hooks/useNews";
import type { NewsItem } from "../types";

const C = {
  surface: "var(--surface)",
  strong: "var(--surface-strong)",
  card: "var(--card)",
  border: "var(--line)",
  text: "var(--text)",
  muted: "var(--muted)",
  teal: "var(--teal)",
  gold: "var(--gold)",
  green: "var(--green)",
  red: "var(--red)",
  blue: "var(--blue)",
};

function levelColor(level: string) {
  if (level === "red") return C.red;
  if (level === "orange") return C.gold;
  return C.muted;
}

function formatTime(ts: number) {
  if (!ts) return "";
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function NewsCard({
  item,
  onInterpret,
  interpreting,
}: {
  item: NewsItem;
  onInterpret: (id: string) => void;
  interpreting: boolean;
}) {
  const interp = item.interpretation;

  return (
    <div
      style={{
        background: C.surface,
        border: `1px solid ${C.border}`,
        borderLeft: `3px solid ${levelColor(item.level)}`,
        borderRadius: 14,
        padding: "16px 20px",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6, flexWrap: "wrap" }}>
            <span style={{ color: C.gold, fontSize: 11, fontWeight: 700 }}>{item.source_name}</span>
            <span style={{ color: C.muted, fontSize: 11 }}>{formatTime(item.timestamp)}</span>
            {item.tags.slice(0, 3).map((tag) => (
              <span
                key={tag}
                style={{
                  color: C.teal,
                  fontSize: 10,
                  border: `1px solid ${C.border}`,
                  borderRadius: 999,
                  padding: "2px 8px",
                }}
              >
                {tag}
              </span>
            ))}
          </div>
          <div style={{ color: C.text, lineHeight: 1.7 }}>{item.content}</div>
        </div>
      </div>

      {/* Interpretation section */}
      {interp?.interpretation ? (
        <div
          style={{
            marginTop: 12,
            padding: "12px 16px",
            borderRadius: 10,
            background: "rgba(99,210,198,0.08)",
            border: "1px solid rgba(99,210,198,0.2)",
          }}
        >
          <div style={{ color: C.teal, fontSize: 11, fontWeight: 700, marginBottom: 4 }}>
            AI 解读 {interp.model ? `(${interp.model})` : ""}
          </div>
          <div style={{ color: C.text, fontSize: 13, lineHeight: 1.7 }}>{interp.interpretation}</div>
        </div>
      ) : interp?.status === "error" ? (
        <div style={{ marginTop: 8, color: C.red, fontSize: 12 }}>
          解读失败：{interp.error || "未知错误"}
        </div>
      ) : (
        <button
          onClick={() => onInterpret(item.id)}
          disabled={interpreting}
          style={{
            marginTop: 10,
            border: `1px solid ${C.border}`,
            borderRadius: 999,
            background: "transparent",
            color: interpreting ? C.muted : C.teal,
            padding: "5px 14px",
            fontSize: 12,
            cursor: interpreting ? "wait" : "pointer",
          }}
        >
          {interpreting ? "解读中..." : "AI 解读"}
        </button>
      )}
    </div>
  );
}

export default function NewsPage() {
  const { items, loading, error, refresh, requestInterpretation } = useNews();
  const [interpretingId, setInterpretingId] = useState<string | null>(null);

  const handleInterpret = async (id: string) => {
    setInterpretingId(id);
    try {
      await requestInterpretation(id);
    } finally {
      setInterpretingId(null);
    }
  };

  return (
    <div style={{ minHeight: "100vh" }}>
      <Header />
      <main style={{ maxWidth: 860, margin: "0 auto", padding: "28px 24px 72px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
          <div>
            <h1 style={{ margin: 0, fontSize: 28 }}>实时快讯</h1>
            <div style={{ color: C.muted, marginTop: 4, fontSize: 13 }}>
              财联社电报 · 自动刷新 · 点击可获取 AI 解读
            </div>
          </div>
          <button
            onClick={refresh}
            disabled={loading}
            style={{
              border: `1px solid ${C.border}`,
              borderRadius: 999,
              background: C.surface,
              color: loading ? C.muted : C.teal,
              padding: "8px 18px",
              cursor: loading ? "wait" : "pointer",
              fontWeight: 700,
            }}
          >
            {loading ? "刷新中..." : "刷新"}
          </button>
        </div>

        {error && (
          <div
            style={{
              borderRadius: 14,
              border: "1px solid rgba(255,126,107,0.32)",
              background: "rgba(255,126,107,0.14)",
              padding: 16,
              color: C.red,
              marginBottom: 16,
            }}
          >
            {error}
          </div>
        )}

        <div style={{ display: "grid", gap: 12 }}>
          {items.map((item) => (
            <ErrorBoundary key={item.id} name="NewsCard">
              <NewsCard
                item={item}
                onInterpret={handleInterpret}
                interpreting={interpretingId === item.id}
              />
            </ErrorBoundary>
          ))}
        </div>

        {!loading && items.length === 0 && !error && (
          <div style={{ color: C.muted, textAlign: "center", marginTop: 60, fontSize: 16 }}>
            暂无新闻数据
          </div>
        )}
      </main>
    </div>
  );
}
