import { useCallback, useRef } from "react";

declare global {
  interface Window {
    grecaptcha?: {
      ready: (cb: () => void) => void;
      execute: (siteKey: string, options: { action: string }) => Promise<string>;
    };
  }
}

export interface UseRecaptchaOptions {
  loadTimeoutMs?: number;
  executeTimeoutMs?: number;
}

const SCRIPT_ID = "google-recaptcha-v3";
const DEFAULT_TIMEOUT_MS = 8000;

function hasReadyGrecaptcha(): boolean {
  return (
    typeof window !== "undefined" &&
    typeof window.grecaptcha?.ready === "function" &&
    typeof window.grecaptcha?.execute === "function"
  );
}

export function useRecaptcha(
  enabled: boolean,
  siteKey: string,
  options?: UseRecaptchaOptions,
) {
  const loadTimeoutMs = options?.loadTimeoutMs ?? DEFAULT_TIMEOUT_MS;
  const executeTimeoutMs = options?.executeTimeoutMs ?? DEFAULT_TIMEOUT_MS;
  const loadPromiseRef = useRef<Promise<void> | null>(null);

  const load = useCallback((): Promise<void> => {
    if (!enabled || !siteKey || typeof document === "undefined") {
      return Promise.resolve();
    }
    if (hasReadyGrecaptcha()) {
      return Promise.resolve();
    }
    if (loadPromiseRef.current) {
      return loadPromiseRef.current;
    }

    const scriptSrc = `https://www.google.com/recaptcha/api.js?render=${encodeURIComponent(siteKey)}`;
    const existing = document.getElementById(SCRIPT_ID) as HTMLScriptElement | null;

    if (existing) {
      if (existing.src === scriptSrc && existing.dataset.recaptchaState === "loading") {
        const waitPromise = new Promise<void>((resolve) => {
          let settled = false;
          const finish = (failed: boolean) => {
            if (settled) return;
            settled = true;
            window.clearTimeout(timer);
            existing.removeEventListener("load", onLoad);
            existing.removeEventListener("error", onError);
            if (failed || !hasReadyGrecaptcha()) {
              existing.dataset.recaptchaState = "error";
              existing.remove();
            }
            if (loadPromiseRef.current === waitPromise) {
              loadPromiseRef.current = null;
            }
            resolve();
          };
          const onLoad = () => finish(false);
          const onError = () => finish(true);
          const timer = window.setTimeout(() => finish(true), loadTimeoutMs);

          existing.addEventListener("load", onLoad, { once: true });
          existing.addEventListener("error", onError, { once: true });
        });
        loadPromiseRef.current = waitPromise;
        return waitPromise;
      }

      // Remove stale, mismatched, or previously failed script tags so retries can recover.
      existing.remove();
    }

    const injectPromise = new Promise<void>((resolve) => {
      const script = document.createElement("script");
      script.id = SCRIPT_ID;
      script.dataset.recaptchaState = "loading";
      script.src = scriptSrc;
      script.async = true;
      script.defer = true;

      let settled = false;
      const finish = (ok: boolean) => {
        if (settled) return;
        settled = true;
        window.clearTimeout(timer);
        if (ok && hasReadyGrecaptcha()) {
          script.dataset.recaptchaState = "loaded";
        } else {
          script.dataset.recaptchaState = "error";
          script.remove();
        }
        if (loadPromiseRef.current === injectPromise) {
          loadPromiseRef.current = null;
        }
        resolve();
      };

      const timer = window.setTimeout(() => finish(false), loadTimeoutMs);
      script.onload = () => finish(true);
      script.onerror = () => finish(false);
      document.head.appendChild(script);
    });

    loadPromiseRef.current = injectPromise;
    return injectPromise;
  }, [enabled, siteKey, loadTimeoutMs]);

  const execute = useCallback(
    async (action: string): Promise<string> => {
      if (!enabled || !siteKey) return "";
      await load();
      const grecaptcha = window.grecaptcha;
      if (
        !grecaptcha ||
        typeof grecaptcha.ready !== "function" ||
        typeof grecaptcha.execute !== "function"
      ) {
        return "";
      }

      return new Promise<string>((resolve) => {
        let settled = false;
        const finish = (token: string) => {
          if (settled) return;
          settled = true;
          window.clearTimeout(timer);
          resolve(token);
        };

        const timer = window.setTimeout(() => finish(""), executeTimeoutMs);

        try {
          grecaptcha.ready(() => {
            try {
              Promise.resolve(grecaptcha.execute(siteKey, { action }))
                .then((token) => finish(typeof token === "string" ? token : ""))
                .catch(() => finish(""));
            } catch {
              finish("");
            }
          });
        } catch {
          finish("");
        }
      });
    },
    [enabled, siteKey, load, executeTimeoutMs],
  );

  return { load, execute };
}
