import { useCallback, useEffect, useState } from "react";
import type { PortfolioData } from "../types/api";

interface PortfolioState {
  data: PortfolioData | null;
  loading: boolean;
  error: string | null;
  retry: () => void;
}

function readBootstrappedPortfolio(): PortfolioData | null {
  if (typeof document === "undefined") return null;
  const el = document.getElementById("portfolio-data");
  if (!el?.textContent) return null;
  try {
    return JSON.parse(el.textContent) as PortfolioData;
  } catch {
    return null;
  }
}

export function usePortfolio(overrideData?: PortfolioData): PortfolioState {
  const [initialData] = useState<PortfolioData | null>(
    () => overrideData ?? readBootstrappedPortfolio(),
  );
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<Omit<PortfolioState, "retry">>(() => ({
    data: initialData,
    loading: initialData === null,
    error: null,
  }));

  const retry = useCallback(() => {
    setState({ data: null, loading: true, error: null });
    setAttempt((n) => n + 1);
  }, []);

  useEffect(() => {
    if (initialData !== null && attempt === 0) return;

    const controller = new AbortController();

    async function load() {
      try {
        const response = await fetch("/api/v1/portfolio", { signal: controller.signal });
        if (!response.ok) {
          throw new Error(`Failed to load portfolio (${response.status})`);
        }
        const json = (await response.json()) as PortfolioData;
        setState({ data: json, loading: false, error: null });
      } catch (err) {
        if ((err as Error).name === "AbortError") return;
        setState({
          data: null,
          loading: false,
          error: "Unable to load portfolio data. Please try again.",
        });
      }
    }

    void load();
    return () => controller.abort();
  }, [initialData, attempt]);

  return { ...state, retry };
}
