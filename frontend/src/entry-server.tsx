import { StrictMode } from "react";
import { renderToString } from "react-dom/server";
import { App } from "./App";
import { ErrorBoundary } from "./components/ErrorBoundary";
import type { PortfolioData } from "./types/api";

export function render(data: PortfolioData, pathname: string): string {
  return renderToString(
    <StrictMode>
      <ErrorBoundary>
        <App initialData={data} initialPath={pathname} />
      </ErrorBoundary>
    </StrictMode>,
  );
}
