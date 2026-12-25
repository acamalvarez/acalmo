import { Menu, Moon, Sparkles, Sun, X } from "lucide-react";
import { type MouseEvent, useEffect, useMemo, useState } from "react";
import { BrandMark } from "./BrandMark";

interface NavbarProps {
  brand: string;
  theme: "light" | "dark";
  onToggleTheme: () => void;
  onOpenChat: () => void;
  showPublications?: boolean;
  isSubpage?: boolean;
  onNavigate?: (href: string) => void;
}

const NAV_LINKS = [
  { href: "#about", id: "about", label: "About" },
  { href: "#skills", id: "skills", label: "Skills" },
  { href: "#experience", id: "experience", label: "Experience" },
  { href: "#projects", id: "projects", label: "Projects" },
  { href: "#publications", id: "publications", label: "Publications" },
  { href: "#contact", id: "contact", label: "Contact" },
];

export function Navbar({
  brand,
  theme: _theme,
  onToggleTheme,
  onOpenChat,
  showPublications = true,
  isSubpage = false,
  onNavigate,
}: NavbarProps) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [activeId, setActiveId] = useState<string | null>(null);
  const visibleLinks = useMemo(
    () => (showPublications ? NAV_LINKS : NAV_LINKS.filter((link) => link.id !== "publications")),
    [showPublications],
  );

  useEffect(() => {
    if (!menuOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [menuOpen]);

  useEffect(() => {
    if (isSubpage || typeof IntersectionObserver === "undefined") return;
    const sections = visibleLinks
      .map((link) => document.getElementById(link.id))
      .filter((el): el is HTMLElement => el !== null);
    if (sections.length === 0) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
        if (visible?.target.id) {
          setActiveId(visible.target.id);
        }
      },
      { rootMargin: "-25% 0px -55% 0px", threshold: [0, 0.25, 0.5] },
    );

    for (const section of sections) {
      observer.observe(section);
    }
    return () => observer.disconnect();
  }, [isSubpage, visibleLinks]);

  const handleLinkClick = (event: MouseEvent<HTMLAnchorElement>, href: string) => {
    setMenuOpen(false);
    if (
      !isSubpage ||
      !onNavigate ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }
    event.preventDefault();
    onNavigate(href);
  };

  const brandHref = isSubpage ? "/" : "#home";
  const resolveHref = (hashHref: string) => (isSubpage ? `/${hashHref}` : hashHref);

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-slate-50/90 backdrop-blur-md dark:border-slate-800/80 dark:bg-[#090d16]/90">
      <nav
        aria-label="Primary navigation"
        className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6"
      >
        <a
          href={brandHref}
          onClick={(event) => handleLinkClick(event, brandHref)}
          className="flex items-center gap-2.5 text-lg font-bold tracking-tight text-slate-900 dark:text-white"
        >
          <BrandMark className="h-7 w-7 shrink-0" />
          <span>{brand}</span>
        </a>

        <ul className="hidden items-center gap-7 md:flex">
          {visibleLinks.map((link) => {
            const href = resolveHref(link.href);
            const isActive = isSubpage ? link.id === "projects" : activeId === link.id;
            return (
              <li key={link.href}>
                <a
                  href={href}
                  onClick={(event) => handleLinkClick(event, href)}
                  aria-current={isActive ? "location" : undefined}
                  className={`text-sm font-medium transition-colors ${
                    isActive
                      ? "text-teal-600 dark:text-teal-400"
                      : "text-slate-600 hover:text-teal-600 dark:text-slate-300 dark:hover:text-teal-400"
                  }`}
                >
                  {link.label}
                </a>
              </li>
            );
          })}
        </ul>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onOpenChat}
            className="hidden items-center gap-1.5 rounded-full border border-teal-500/30 bg-teal-500/10 px-3.5 py-1.5 text-xs font-semibold text-teal-700 transition hover:bg-teal-500/20 dark:text-teal-300 sm:inline-flex"
          >
            <Sparkles aria-hidden="true" className="h-3.5 w-3.5" />
            Ask AI Twin
          </button>

          <button
            type="button"
            onClick={onToggleTheme}
            aria-label="Toggle dark mode"
            className="rounded-lg p-2 text-slate-600 transition hover:bg-slate-200/70 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
          >
            <Sun aria-hidden="true" className="hidden h-5 w-5 dark:block" />
            <Moon aria-hidden="true" className="block h-5 w-5 dark:hidden" />
          </button>

          <button
            type="button"
            onClick={() => setMenuOpen((open) => !open)}
            aria-label="Toggle navigation menu"
            aria-expanded={menuOpen}
            className="rounded-lg p-2 text-slate-600 transition hover:bg-slate-200/70 md:hidden dark:text-slate-300 dark:hover:bg-slate-800"
          >
            {menuOpen ? (
              <X aria-hidden="true" className="h-5 w-5" />
            ) : (
              <Menu aria-hidden="true" className="h-5 w-5" />
            )}
          </button>
        </div>
      </nav>

      {menuOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-4 md:hidden dark:border-slate-800 dark:bg-slate-950">
          <ul className="flex flex-col gap-3">
            {visibleLinks.map((link) => {
              const href = resolveHref(link.href);
              return (
                <li key={link.href}>
                  <a
                    href={href}
                    onClick={(event) => handleLinkClick(event, href)}
                    className="block rounded-md px-2 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100 hover:text-teal-600 dark:text-slate-200 dark:hover:bg-slate-900 dark:hover:text-teal-400"
                  >
                    {link.label}
                  </a>
                </li>
              );
            })}
          </ul>
          <button
            type="button"
            onClick={() => {
              setMenuOpen(false);
              onOpenChat();
            }}
            className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-sm font-medium text-white hover:bg-teal-500"
          >
            <Sparkles aria-hidden="true" className="h-4 w-4" />
            Chat with AI Twin
          </button>
        </div>
      )}
    </header>
  );
}
