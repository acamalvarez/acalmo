import { useCallback, useEffect, useState } from "react";

function normalizePathname(raw: string): string {
  const withoutTrailing = raw.replace(/\/+$/, "");
  return withoutTrailing === "" ? "/" : withoutTrailing;
}

function getInitialPathname(initialPath?: string): string {
  if (initialPath !== undefined) {
    return normalizePathname(initialPath);
  }
  if (typeof window === "undefined") {
    return "/";
  }
  return normalizePathname(window.location.pathname);
}

export function usePathname(initialPath?: string) {
  const [pathname, setPathname] = useState<string>(() => getInitialPathname(initialPath));

  useEffect(() => {
    if (typeof window === "undefined") return;
    const onPopState = () => {
      setPathname(normalizePathname(window.location.pathname));
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const navigate = useCallback((href: string) => {
    if (typeof window === "undefined") return;
    const url = new URL(href, window.location.origin);
    const nextPath = normalizePathname(url.pathname);
    const nextHref = `${nextPath}${url.hash}`;

    if (window.location.pathname !== nextPath || window.location.hash !== url.hash) {
      window.history.pushState(null, "", nextHref);
    }

    setPathname(nextPath);

    if (url.hash) {
      const targetId = url.hash.slice(1);
      window.requestAnimationFrame(() => {
        window.requestAnimationFrame(() => {
          document.getElementById(targetId)?.scrollIntoView({ behavior: "smooth" });
        });
      });
    } else {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }, []);

  return { pathname, navigate };
}
