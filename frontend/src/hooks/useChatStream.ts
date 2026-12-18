import { useCallback, useEffect, useRef, useState } from "react";

export interface ChatMessage {
  id: string;
  sender: "user" | "bot";
  content: string;
}

const WELCOME_MESSAGE: ChatMessage = {
  id: "welcome",
  sender: "bot",
  content:
    "Hi! I'm **Acalmo's Digital Twin**. Ask me anything about Andrés's Python/Cloud experience, projects, skills, or publications.",
};

const FALLBACK_ERROR_MESSAGE =
  "Sorry, the assistant is temporarily unavailable. Please try again later.";

let fallbackIdCounter = 0;

function createMessageId(prefix: "u" | "b"): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `${prefix}-${crypto.randomUUID()}`;
  }
  fallbackIdCounter += 1;
  return `${prefix}-${Date.now()}-${fallbackIdCounter}`;
}

export function useChatStream(getCaptchaToken?: () => Promise<string>) {
  const [messages, setMessages] = useState<ChatMessage[]>([WELCOME_MESSAGE]);
  const [streaming, setStreaming] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
      abortRef.current = null;
    };
  }, []);

  const stop = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setStreaming(false);
  }, []);

  const sendMessage = useCallback(
    async (rawText: string) => {
      const text = rawText.trim();
      if (!text || abortRef.current) return;

      const userId = createMessageId("u");
      const botId = createMessageId("b");
      setMessages((prev) => [...prev, { id: userId, sender: "user", content: text }]);
      setStreaming(true);

      const controller = new AbortController();
      abortRef.current = controller;
      let botMessageAdded = false;
      let accumulated = "";

      try {
        const captchaToken = getCaptchaToken ? await getCaptchaToken() : "";
        if (controller.signal.aborted) {
          return;
        }

        const response = await fetch("/api/v1/twin/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text, captcha_token: captchaToken }),
          signal: controller.signal,
        });

        if (!response.ok || !response.body) {
          let fallback = FALLBACK_ERROR_MESSAGE;
          if (response.status === 429) {
            fallback = "You're sending messages too quickly. Please wait a moment and try again.";
          } else if (response.status === 400) {
            const body = (await response.json().catch(() => null)) as { detail?: unknown } | null;
            if (typeof body?.detail === "string" && body.detail.trim()) {
              fallback = body.detail;
            }
          }
          setMessages((prev) => [...prev, { id: botId, sender: "bot", content: fallback }]);
          return;
        }

        botMessageAdded = true;
        setMessages((prev) => [...prev, { id: botId, sender: "bot", content: "" }]);
        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let streamCompleted = false;

        try {
          while (true) {
            const { value, done } = await reader.read();
            if (done) {
              streamCompleted = true;
              const remainder = decoder.decode();
              if (remainder) {
                accumulated += remainder;
              }
              const finalContent = accumulated.trim() ? accumulated : FALLBACK_ERROR_MESSAGE;
              setMessages((prev) =>
                prev.map((msg) => (msg.id === botId ? { ...msg, content: finalContent } : msg)),
              );
              break;
            }
            if (value) {
              accumulated += decoder.decode(value, { stream: true });
              const nextContent = accumulated;
              setMessages((prev) =>
                prev.map((msg) => (msg.id === botId ? { ...msg, content: nextContent } : msg)),
              );
            }
          }
        } finally {
          if (!streamCompleted) {
            void reader.cancel().catch(() => {});
          }
          reader.releaseLock();
        }
      } catch (err) {
        if ((err as Error).name === "AbortError") {
          if (botMessageAdded && !accumulated) {
            setMessages((prev) => prev.filter((msg) => msg.id !== botId));
          }
        } else if (botMessageAdded) {
          const errorContent = accumulated
            ? `${accumulated}\n\n*(Connection interrupted. Please try again.)*`
            : FALLBACK_ERROR_MESSAGE;
          setMessages((prev) =>
            prev.map((msg) => (msg.id === botId ? { ...msg, content: errorContent } : msg)),
          );
        } else {
          setMessages((prev) => [
            ...prev,
            { id: botId, sender: "bot", content: FALLBACK_ERROR_MESSAGE },
          ]);
        }
      } finally {
        if (abortRef.current === controller) {
          abortRef.current = null;
          setStreaming(false);
        }
      }
    },
    [getCaptchaToken],
  );

  return { messages, streaming, sendMessage, stop };
}
