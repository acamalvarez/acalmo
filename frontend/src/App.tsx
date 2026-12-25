import { RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { About } from "./components/About";
import { ChatbotWidget } from "./components/ChatbotWidget";
import { ContactForm } from "./components/ContactForm";
import { Footer } from "./components/Footer";
import { Hero } from "./components/Hero";
import { Navbar } from "./components/Navbar";
import { ProjectDetail } from "./components/ProjectDetail";
import { Projects } from "./components/Projects";
import { Publications } from "./components/Publications";
import { Qualifications } from "./components/Qualifications";
import { Skills } from "./components/Skills";
import { usePathname } from "./hooks/usePathname";
import { usePortfolio } from "./hooks/usePortfolio";
import { useTheme } from "./hooks/useTheme";
import type { PortfolioData } from "./types/api";

const HOME_PAGE_TITLE = "Andrés Álvarez | Python, Cloud & AI Engineer — acalmo";

interface AppProps {
  initialData?: PortfolioData;
  initialPath?: string;
}

function LoadingSkeleton() {
  return (
    <div className="min-h-screen" aria-busy="true" aria-label="Loading portfolio">
      <div className="h-16 border-b border-slate-200/80 bg-slate-50/90 dark:border-slate-800/80 dark:bg-[#090d16]/90" />
      <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 sm:py-24 lg:grid-cols-12">
        <div className="space-y-5 lg:col-span-7">
          <div className="h-7 w-56 animate-pulse rounded-full bg-slate-200 dark:bg-slate-800" />
          <div className="h-14 w-3/4 animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
          <div className="h-6 w-5/6 animate-pulse rounded-lg bg-slate-200/80 dark:bg-slate-800/80" />
          <div className="flex gap-3 pt-3">
            <div className="h-11 w-32 animate-pulse rounded-xl bg-teal-600/30" />
            <div className="h-11 w-36 animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
          </div>
        </div>
        <div className="lg:col-span-5">
          <div className="h-64 animate-pulse rounded-3xl border border-slate-200/80 bg-white/80 dark:border-slate-800 dark:bg-slate-900/60" />
        </div>
      </div>
    </div>
  );
}

export function App({ initialData, initialPath }: AppProps = {}) {
  const { theme, toggleTheme } = useTheme();
  const { data, loading, error, retry } = usePortfolio(initialData);
  const { pathname, navigate } = usePathname(initialPath);
  const [chatOpen, setChatOpen] = useState(false);

  const projectMatch = pathname.match(/^\/projects\/([^/]+)$/);
  const matchedProjectId = projectMatch?.[1];
  const activeProject =
    data && matchedProjectId ? data.projects.find((p) => p.id === matchedProjectId) : undefined;
  const isHome = pathname === "/";
  const isSubpage = !isHome;

  useEffect(() => {
    if (typeof document === "undefined" || !data) return;
    if (activeProject) {
      document.title = `${activeProject.title} — ${data.profile.name} | ${data.profile.brand}`;
    } else if (isHome) {
      document.title = HOME_PAGE_TITLE;
    } else {
      document.title = `Page Not Found — ${data.profile.brand}`;
    }
  }, [activeProject, data, isHome]);

  if (loading) {
    return <LoadingSkeleton />;
  }

  if (error || !data) {
    return (
      <div className="flex min-h-screen items-center justify-center px-4 text-center">
        <div className="max-w-md rounded-2xl border border-rose-500/30 bg-white p-6 shadow-xs dark:bg-slate-900">
          <p className="text-sm font-medium text-rose-600 dark:text-rose-400">
            {error ?? "Unable to load portfolio."}
          </p>
          <button
            type="button"
            onClick={retry}
            className="mt-4 inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-teal-500"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Try Again
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-teal-600 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white focus:shadow-lg"
      >
        Skip to main content
      </a>

      <Navbar
        brand={data.profile.brand}
        theme={theme}
        onToggleTheme={toggleTheme}
        onOpenChat={() => setChatOpen(true)}
        showPublications={data.publications.length > 0}
        isSubpage={isSubpage}
        onNavigate={navigate}
      />

      <main id="main-content">
        {activeProject ? (
          <ProjectDetail
            project={activeProject}
            otherProjects={data.projects.filter((p) => p.id !== activeProject.id)}
            profile={data.profile}
            onNavigate={navigate}
            onOpenChat={() => setChatOpen(true)}
          />
        ) : isHome ? (
          <>
            <Hero profile={data.profile} onOpenChat={() => setChatOpen(true)} />
            <About profile={data.profile} />
            <Skills skills={data.skills} />
            <Qualifications works={data.works} educations={data.educations} />
            <Projects projects={data.projects} onNavigate={navigate} />
            <Publications publications={data.publications} />
            <ContactForm profile={data.profile} config={data.config} />
          </>
        ) : (
          <section className="mx-auto max-w-lg px-4 py-24 text-center">
            <p className="font-mono text-xs font-semibold uppercase tracking-widest text-teal-600 dark:text-teal-400">
              Error 404
            </p>
            <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              Page not found
            </h1>
            <p className="mt-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
              The page you&apos;re looking for doesn&apos;t exist or has been moved.
            </p>
            <a
              href="/"
              onClick={(event) => {
                if (
                  event.button === 0 &&
                  !event.metaKey &&
                  !event.ctrlKey &&
                  !event.shiftKey &&
                  !event.altKey
                ) {
                  event.preventDefault();
                  navigate("/");
                }
              }}
              className="mt-6 inline-flex items-center rounded-xl bg-teal-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-teal-500"
            >
              Back to Portfolio
            </a>
          </section>
        )}
      </main>

      <Footer
        profile={data.profile}
        showPublications={data.publications.length > 0}
        isSubpage={isSubpage}
        onNavigate={navigate}
      />
      <ChatbotWidget open={chatOpen} onOpenChange={setChatOpen} config={data.config} />
    </div>
  );
}

export default App;
