import { useState, useEffect, useCallback, useRef } from "react";
import { fetchNewsFeed, interpretNews } from "../api/newsApi";
import type { NewsItem, NewsInterpretation } from "../types";

export function useNews(autoRefreshMs = 30_000) {
  const [items, setItems] = useState<NewsItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval>>();

  const load = useCallback(async () => {
    try {
      const resp = await fetchNewsFeed(30);
      setItems(resp.items);
      setError(null);
    } catch {
      setError("无法加载新闻");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    timerRef.current = setInterval(load, autoRefreshMs);
    return () => clearInterval(timerRef.current);
  }, [load, autoRefreshMs]);

  const requestInterpretation = useCallback(
    async (itemId: string): Promise<NewsInterpretation | null> => {
      const item = items.find((i) => i.id === itemId);
      if (!item) return null;

      const result = await interpretNews(item.content);

      setItems((prev) =>
        prev.map((i) => (i.id === itemId ? { ...i, interpretation: result } : i)),
      );
      return result;
    },
    [items],
  );

  return { items, loading, error, refresh: load, requestInterpretation };
}
