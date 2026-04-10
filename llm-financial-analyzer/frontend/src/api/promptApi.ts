import { api } from "./analysisApi";

export async function getPrompts() {
  const { data } = await api.get("/api/prompt");
  return data;
}

export async function createPrompt(name: string, content: string) {
  const { data } = await api.post("/api/prompt", { name, content });
  return data;
}

export async function updatePrompt(id: string, name?: string, content?: string) {
  const { data } = await api.put(`/api/prompt/${id}`, { name, content });
  return data;
}

export async function deletePrompt(id: string) {
  const { data } = await api.delete(`/api/prompt/${id}`);
  return data;
}