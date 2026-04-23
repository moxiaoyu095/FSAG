import { api } from "./analysisApi";
import type { NewsFeedResponse, NewsInterpretation } from "../types";

export async function fetchNewsFeed(limit = 20): Promise<NewsFeedResponse> {
  const { data } = await api.get<NewsFeedResponse>("/api/news/feed", {
    params: { limit },
  });
  return data;
}

export async function interpretNews(content: string): Promise<NewsInterpretation> {
  const { data } = await api.post<NewsInterpretation>("/api/news/interpret", {
    content,
  });
  return data;
}
