import { Bot, Maximize2, Minimize2, Send, Square, X } from "lucide-react";
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import Markdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import { useChatStream } from "../hooks/useChatStream";
import { useRecaptcha } from "../hooks/useRecaptcha";
import type { PublicConfig } from "../types/api";

const MARKDOWN_DISALLOWED_ELEMENTS = ["img"];
const MARKDOWN_COMPONENTS: Components = {
  a: ({ node: _node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" />,
};

export interface ChatbotDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  config?: PublicConfig;
}

const STARTER_PROMPTS = [
  "What's Andrés's Python & GCP experience?",
  "Tell me about his featured projects",
  "How can I contact Andrés?",
];

export function ChatbotDialog({ open, onOpenChange, config }: ChatbotDialogProps) {
  const recaptchaEnabled = config?.recaptcha_enabled ?? false;
  const recaptchaSiteKey = config?.recaptcha_site_key ?? "";
  const { load: loadRecaptcha, execute: executeRecaptcha } = useRecaptcha(
    recaptchaEnabled,
    recaptchaSiteKey,
  );
  const getCaptchaToken = useCallback(() => executeRecaptcha("twin_chat"), [executeRecaptcha]);
  const { messages, streaming, sendMessage, stop } = useChatStream(getCaptchaToken);
  const [expanded, setExpanded] = useState(false);
  const [draft, setDraft] = useState("");
  const endRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!open) return;
    void loadRecaptcha();
  }, [open, loadRecaptcha]);

  useEffect(() => {
    if (!open) return;
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open]);

  useEffect(() => {
    if (!open) return;
    inputRef.current?.focus();

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setExpanded(false);
        onOpenChange(false);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open, onOpenChange]);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!draft.trim() || streaming) return;
    const text = draft;
    setDraft("");
    void sendMessage(text);
  };

  if (!open) return null;

  return (
    <section
      role="dialog"
      aria-modal={expanded || undefined}
      aria-label="Acalmo's Digital Twin Chat"
      className={`fixed z-50 flex flex-col overflow-hidden border border-slate-200 bg-white shadow-2xl transition-[width,height,transform,opacity] duration-200 dark:border-slate-700 dark:bg-slate-900 ${
        expanded
          ? "inset-4 rounded-2xl sm:inset-auto sm:top-1/2 sm:left-1/2 sm:h-[80vh] sm:w-[640px] sm:-translate-x-1/2 sm:-translate-y-1/2"
          : "right-4 bottom-4 left-4 h-[520px] max-h-[82vh] rounded-2xl sm:left-auto sm:right-6 sm:bottom-6 sm:w-[390px]"
      }`}
    >
      <header className="flex items-center justify-between bg-gradient-to-r from-teal-600 to-emerald-600 px-4 py-3.5 text-white">
        <div className="flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/15">
            <Bot className="h-4 w-4" />
          </span>
          <div>
            <h2 className="text-sm font-semibold">Acalmo&apos;s Twin</h2>
            <p className="text-[11px] text-teal-100">Powered by Vertex AI · Gemini</p>
          </div>
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            aria-label={expanded ? "Minimize chat" : "Expand chat"}
            className="rounded-lg p-1.5 text-white/90 transition hover:bg-white/15"
          >
            {expanded ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
          </button>
          <button
            type="button"
            onClick={() => {
              setExpanded(false);
              onOpenChange(false);
            }}
            aria-label="Close chat"
            className="rounded-lg p-1.5 text-white/90 transition hover:bg-white/15"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </header>

      <div
        role="log"
        aria-live="polite"
        aria-relevant="additions text"
        className="flex-1 space-y-3 overflow-y-auto bg-slate-50 p-4 dark:bg-slate-950/70"
      >
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.sender === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`min-w-0 max-w-[85%] break-words rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
                msg.sender === "user"
                  ? "rounded-br-sm bg-teal-600 text-white"
                  : "twin-markdown rounded-bl-sm border border-slate-200 bg-white text-slate-800 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
              }`}
            >
              {msg.sender === "bot" ? (
                msg.content ? (
                  <Markdown
                    remarkPlugins={[remarkGfm]}
                    disallowedElements={MARKDOWN_DISALLOWED_ELEMENTS}
                    components={MARKDOWN_COMPONENTS}
                  >
                    {msg.content}
                  </Markdown>
                ) : (
                  <span className="inline-flex items-center gap-1 py-1 text-slate-400">
                    <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-teal-500 [animation-delay:-0.3s]" />
                    <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-teal-500 [animation-delay:-0.15s]" />
                    <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-teal-500" />
                  </span>
                )
              ) : (
                msg.content
              )}
            </div>
          </div>
        ))}

        {messages.length === 1 && !streaming && (
          <div className="flex flex-wrap gap-1.5 pt-1">
            {STARTER_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => void sendMessage(prompt)}
                className="rounded-full border border-teal-500/30 bg-white px-3 py-1 text-xs text-teal-700 transition hover:bg-teal-50 dark:bg-slate-900 dark:text-teal-300 dark:hover:bg-slate-800"
              >
                {prompt}
              </button>
            ))}
          </div>
        )}

        <div ref={endRef} />
      </div>

      <form
        onSubmit={handleSubmit}
        className="flex items-center gap-2 border-t border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900"
      >
        <input
          ref={inputRef}
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Ask about skills, projects, experience..."
          maxLength={4096}
          disabled={streaming}
          className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-sm text-slate-900 outline-none transition focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
        />
        {streaming ? (
          <button
            type="button"
            onClick={stop}
            aria-label="Stop generating"
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-rose-600 text-white transition hover:bg-rose-500"
          >
            <Square className="h-4 w-4 fill-current" />
          </button>
        ) : (
          <button
            type="submit"
            disabled={!draft.trim()}
            aria-label="Send message"
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-600 text-white transition hover:bg-teal-500 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
          </button>
        )}
      </form>
    </section>
  );
}

export default ChatbotDialog;
