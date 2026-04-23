import { useState, useEffect } from "react";
import { getPrompts } from "../api/promptApi";
import type { PromptTemplate } from "../types";

export function usePrompt() {
  const [prompts, setPrompts] = useState<PromptTemplate[]>([]);
  useEffect(() => { getPrompts().then(setPrompts).catch(() => {}); }, []);
  return { prompts };
}