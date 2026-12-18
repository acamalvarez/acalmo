import { MessageSquare } from "lucide-react";
import { Suspense, lazy, useEffect, useState } from "react";
import type { PublicConfig } from "../types/api";

const loadChatbotDialog = () => import("./ChatbotDialog");
const ChatbotDialog = lazy(loadChatbotDialog);

interface ChatbotWidgetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  config?: PublicConfig;
}

export function ChatbotWidget({ open, onOpenChange, config }: ChatbotWidgetProps) {
  const [hasOpened, setHasOpened] = useState(open);

  useEffect(() => {
    if (open) {
      setHasOpened(true);
    }
  }, [open]);

  const handlePrefetch = () => {
    void loadChatbotDialog();
  };

  return (
    <>
      {!open && (
        <button
          type="button"
          onClick={() => onOpenChange(true)}
          onMouseEnter={handlePrefetch}
          onFocus={handlePrefetch}
          aria-label="Open Digital Twin Chat"
          className="fixed right-6 bottom-6 z-50 flex h-14 w-14 items-center justify-center rounded-full bg-teal-600 text-white shadow-lg shadow-teal-600/30 transition hover:scale-105 hover:bg-teal-500"
        >
          <MessageSquare className="h-6 w-6" />
        </button>
      )}

      {hasOpened && (
        <Suspense
          fallback={
            open ? (
              <div
                role="status"
                aria-label="Loading Digital Twin Chat"
                className="fixed right-4 bottom-4 left-4 z-50 flex h-[520px] max-h-[82vh] items-center justify-center rounded-2xl border border-slate-200 bg-white shadow-2xl sm:left-auto sm:right-6 sm:bottom-6 sm:w-[390px] dark:border-slate-700 dark:bg-slate-900"
              >
                <span className="font-mono text-xs text-slate-500 dark:text-slate-400">
                  Loading AI Twin...
                </span>
              </div>
            ) : null
          }
        >
          <ChatbotDialog open={open} onOpenChange={onOpenChange} config={config} />
        </Suspense>
      )}
    </>
  );
}
