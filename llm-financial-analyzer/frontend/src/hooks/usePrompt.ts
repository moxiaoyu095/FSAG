import { useState, useEffect } from "react";
import { getPrompts } from "../api/promptApi";

export function usePrompt() {
  const [prompts, setPrompts] = useState<{ id: number; name: string; content: string }[]>([]);
  useEffect(() => { getPrompts().then(setPrompts).catch(() => {}); }, []);
  return { prompts };
}