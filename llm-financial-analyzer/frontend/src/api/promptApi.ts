import { api } from "./analysisApi";
import type { PromptTemplate } from "../types";

export async function getPrompts(): Promise<PromptTemplate[]> {
  const { data } = await api.get<PromptTemplate[]>("/api/prompt");
  return data;
}

export async function createPrompt(name: string, content: string): Promise<PromptTemplate> {
  const { data } = await api.post<PromptTemplate>("/api/prompt", { name, content });
  return data;
}

export async function updatePrompt(id: string, name?: string, content?: string): Promise<PromptTemplate> {
  const { data } = await api.put<PromptTemplate>(`/api/prompt/${id}`, { name, content });
  return data;
}

export async function deletePrompt(id: string): Promise<{ ok: boolean }> {
  const { data } = await api.delete<{ ok: boolean }>(`/api/prompt/${id}`);
  return data;
}