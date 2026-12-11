"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { api, ChatMessage } from "@/lib/api";

export function ChatSidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [historyLoaded, setHistoryLoaded] = useState(false);
  const [error, setError] = useState("");
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open || historyLoaded) return;
    let mounted = true;
    api.chatHistory()
      .then((h) => { if (mounted) { setMessages(h); setHistoryLoaded(true); } })
      .catch((e) => { if (mounted) setError(e instanceof Error ? e.message : "Failed to load conversation"); });
    return () => { mounted = false; };
  }, [open, historyLoaded]);

  useEffect(() => {
    const el = logRef.current;
    if (el && typeof el.scrollTo === "function") {
      el.scrollTo({ top: el.scrollHeight });
    }
  }, [messages, loading]);

  async function send(e: FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;
    setError("");
    setLoading(true);
    setInput("");
    const tempId = -Date.now();
    setMessages((m) => [...m, { id: tempId, role: "user", content: text, created_at: "" }]);
    try {
      const res = await api.aiChat({ message: text });
      setMessages((m) => [...m, { id: tempId - 1, role: "assistant", content: res.reply, created_at: "" }]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI request failed");
      setMessages((m) => m.filter((msg) => msg.id !== tempId));
      setInput(text);
    } finally {
      setLoading(false);
    }
  }

  if (!open) return null;

  return (
    <>
      <div className="chat-backdrop" onClick={onClose} aria-hidden="true" />
      <aside className="chat-panel" role="dialog" aria-label="AI assistant">
        <header className="chat-head">
          <div>
            <div className="chat-title">AI assistant</div>
            <div className="chat-sub">Ask about tasks, workload, and availability</div>
          </div>
          <button className="btn btn-secondary btn-sm" type="button" onClick={onClose}>Close</button>
        </header>
        <div className="chat-log" ref={logRef}>
          {messages.length === 0 && !error && (
            <p className="muted">No messages yet. Ask about tasks, workload, availability, or allocation.</p>
          )}
          {messages.map((m) => (
            <div key={m.id} className={`chat-msg ${m.role}`}>{m.content}</div>
          ))}
          {loading && <div className="chat-msg assistant">Thinking...</div>}
        </div>
        {error && <div className="chat-error" role="alert">{error}</div>}
        <form className="chat-form" onSubmit={send}>
          <input
            id="chat-input"
            className="input"
            aria-label="Message"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about tasks or workload..."
          />
          <button className="btn btn-primary" type="submit" disabled={loading || !input.trim()}>
            {loading ? "Sending..." : "Send"}
          </button>
        </form>
      </aside>
    </>
  );
}
