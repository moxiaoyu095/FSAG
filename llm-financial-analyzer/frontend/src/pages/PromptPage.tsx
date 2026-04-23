import { useState, useEffect } from "react";
import { getPrompts, createPrompt, updatePrompt, deletePrompt } from "../api/promptApi";
import Header from "../components/common/Header";
import type { PromptTemplate } from "../types";

const C = {
  bg:"#1e1e2e",surface:"#181825",card:"#313244",border:"#45475a",
  text:"#cdd6f4",sub:"#6c7086",blue:"#89b4fa",green:"#a6e3a1",
  yellow:"#f9e2af",red:"#f38ba8",orange:"#fab387",
};

interface Prompt extends PromptTemplate {}

export default function PromptPage() {
  const [prompts, setPrompts] = useState<Prompt[]>([]);
  const [selected, setSelected] = useState<Prompt | null>(null);
  const [name, setName] = useState("");
  const [content, setContent] = useState("");
  const [status, setStatus] = useState("");

  const load = async () => {
    const r = await getPrompts();
    setPrompts(r);
  };

  useEffect(() => { load(); }, []);

  const select = (p: Prompt) => { setSelected(p); setName(p.name); setContent(p.content); };

  const save = async () => {
    if (!name || !content) return;
    if (selected) { await updatePrompt(selected.id, name, content); setStatus("Saved"); }
    else { await createPrompt(name, content); setStatus("Created"); }
    load();
    setTimeout(() => setStatus(""), 2000);
  };

  const del = async () => {
    if (!selected) return;
    if (!confirm(`Delete "${selected.name}"?`)) return;
    await deletePrompt(selected.id);
    setSelected(null); setName(""); setContent("");
    load();
  };

  const newPrompt = () => { setSelected(null); setName(""); setContent(""); };

  return (
    <div style={{ minHeight: "100vh", background: C.bg }}>
      <Header />
      <div style={{ maxWidth: 1000, margin: "0 auto", padding: "24px" }}>
        <h2 style={{ color: C.yellow, marginBottom: 20 }}>Prompt Templates</h2>
        <div style={{ display: "grid", gridTemplateColumns: "240px 1fr", gap: 20 }}>
          <div style={{ background: C.surface, borderRadius: 10, border: `1px solid ${C.border}`, overflow: "hidden" }}>
            <div style={{ padding: "12px 16px", borderBottom: `1px solid ${C.border}`, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ color: C.sub, fontSize: 12 }}>Templates</span>
              <button onClick={newPrompt} style={{ background: C.blue, border: "none", borderRadius: 4, color: "#1e1e2e", padding: "2px 10px", cursor: "pointer", fontSize: 11, fontWeight: 700 }}>+ New</button>
            </div>
            {prompts.map(p => (
              <div key={p.id} onClick={() => select(p)}
                style={{ padding: "12px 16px", cursor: "pointer", borderBottom: `1px solid ${C.border}`, background: selected?.id === p.id ? C.card : "transparent", color: selected?.id === p.id ? C.blue : C.text }}>
                {p.name}
              </div>
            ))}
          </div>
          <div style={{ background: C.surface, borderRadius: 10, border: `1px solid ${C.border}`, padding: 24 }}>
            <input value={name} onChange={e => setName(e.target.value)} placeholder="Template name..."
              style={{ width: "100%", background: C.card, border: `1px solid ${C.border}`, borderRadius: 6, color: C.text, padding: "8px 12px", marginBottom: 12, fontSize: 14, boxSizing: "border-box" as const }} />
            <textarea value={content} onChange={e => setContent(e.target.value)} placeholder="Prompt content..."
              rows={16}
              style={{ width: "100%", background: C.card, border: `1px solid ${C.border}`, borderRadius: 6, color: C.text, padding: "10px 12px", fontSize: 13, fontFamily: "monospace", resize: "vertical", boxSizing: "border-box" as const }} />
            <div style={{ marginTop: 12, display: "flex", gap: 8, alignItems: "center" }}>
              <button onClick={save} style={{ background: C.green, border: "none", borderRadius: 6, color: "#1e1e2e", padding: "8px 20px", fontWeight: 700, cursor: "pointer" }}>Save</button>
              {selected && <button onClick={del} style={{ background: C.red, border: "none", borderRadius: 6, color: "#1e1e2e", padding: "8px 20px", fontWeight: 700, cursor: "pointer" }}>Delete</button>}
              {status && <span style={{ color: C.green }}>{status}</span>}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}