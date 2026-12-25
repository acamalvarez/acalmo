import { ArrowRight, Award, Download, ExternalLink, Github, Linkedin, MapPin, Sparkles, Twitter } from "lucide-react";
import type { Profile } from "../types/api";
import { ResponsiveImage } from "./ResponsiveImage";

interface HeroProps {
  profile: Profile;
  onOpenChat: () => void;
}

function getCredentialProviderLabel(url: string): string {
  try {
    const hostname = new URL(url).hostname.toLowerCase();
    if (hostname === "credly.com" || hostname.endsWith(".credly.com")) {
      return "Credly Badge";
    }
    if (hostname === "credential.net" || hostname.endsWith(".credential.net")) {
      return "Accredible Credential";
    }
  } catch {
    // Fall back to generic label for malformed URLs.
  }
  return "Verified Credential";
}

function SocialIcon({ icon }: { icon: string }) {
  switch (icon) {
    case "github":
      return <Github aria-hidden="true" className="h-4 w-4" />;
    case "linkedin":
      return <Linkedin aria-hidden="true" className="h-4 w-4" />;
    case "twitter":
      return <Twitter aria-hidden="true" className="h-4 w-4" />;
    default:
      return <ExternalLink aria-hidden="true" className="h-4 w-4" />;
  }
}

export function Hero({ profile, onOpenChat }: HeroProps) {
  return (
    <section id="home" className="relative overflow-hidden py-16 sm:py-24">
      <div aria-hidden="true" className="hero-glow pointer-events-none absolute inset-0 -z-10" />

      <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-teal-600/20 bg-teal-50 px-3.5 py-1 text-xs font-medium text-teal-800 dark:border-teal-400/20 dark:bg-teal-950/60 dark:text-teal-300">
            <span aria-hidden="true" className="h-2 w-2 rounded-full bg-emerald-500" />
            <span>{profile.role}</span>
            <span aria-hidden="true" className="text-slate-400">·</span>
            <span className="inline-flex items-center gap-1">
              <MapPin aria-hidden="true" className="h-3 w-3" />
              {profile.location}
            </span>
          </div>

          <h1 className="text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl dark:text-white">
            Hi, I&apos;m{" "}
            <span className="bg-gradient-to-r from-teal-600 via-emerald-600 to-cyan-600 bg-clip-text text-transparent dark:from-teal-400 dark:via-emerald-400 dark:to-cyan-400">
              {profile.name}
            </span>
            <span className="mt-2 block text-xl font-semibold tracking-normal text-slate-700 sm:text-2xl dark:text-slate-200">
              Python, Cloud &amp; AI Engineer
            </span>
          </h1>

          <p className="mt-5 max-w-2xl text-lg leading-relaxed text-slate-600 dark:text-slate-300">
            {profile.tagline}
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3.5">
            <a
              href="#contact"
              className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-3 text-sm font-semibold text-white shadow-sm shadow-teal-600/20 transition hover:bg-teal-500"
            >
              Contact Me
              <ArrowRight aria-hidden="true" className="h-4 w-4" />
            </a>

            <button
              type="button"
              onClick={onOpenChat}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-800 transition hover:border-teal-500/50 hover:text-teal-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-teal-400/50 dark:hover:text-teal-300"
            >
              <Sparkles aria-hidden="true" className="h-4 w-4 text-teal-600 dark:text-teal-400" />
              Ask my AI Twin
            </button>

            <a
              href={profile.resume_url}
              download
              className="inline-flex items-center gap-2 rounded-xl px-4 py-3 text-sm font-medium text-slate-600 transition hover:bg-slate-200/60 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800/80 dark:hover:text-white"
            >
              <Download aria-hidden="true" className="h-4 w-4" />
              Download CV
            </a>
          </div>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            {profile.socials.map((social) => (
              <a
                key={social.name}
                href={social.url}
                target="_blank"
                rel="me noopener noreferrer"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white/90 px-3 py-2 text-xs font-medium text-slate-600 transition hover:border-teal-500/50 hover:text-teal-600 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-300 dark:hover:border-teal-400/40 dark:hover:text-teal-400"
              >
                <SocialIcon icon={social.icon} />
                <span>{social.name}</span>
              </a>
            ))}
          </div>
        </div>

        <div className="lg:col-span-5">
          <div className="rounded-3xl border border-slate-200/90 bg-white/95 p-6 shadow-xl shadow-slate-900/5 dark:border-slate-800 dark:bg-slate-900/90 dark:shadow-none">
            <div className="flex items-center gap-4">
              <ResponsiveImage
                src={profile.avatar_url}
                alt={profile.avatar_alt || `Portrait of ${profile.name}`}
                width={80}
                height={80}
                sizes="80px"
                fetchPriority="high"
                decoding="sync"
                className="h-20 w-20 rounded-2xl object-cover ring-2 ring-teal-500/30"
              />
              <div>
                <h2 className="font-mono text-xs uppercase tracking-wider text-teal-600 dark:text-teal-400">
                  Verified Credentials
                </h2>
                <p className="mt-0.5 text-lg font-semibold text-slate-900 dark:text-white">
                  {profile.short_name}
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400">{profile.role}</p>
              </div>
            </div>

            {profile.certifications.length > 0 && (
              <div className="mt-5 space-y-2.5">
                {profile.certifications.map((cert) => (
                  <a
                    key={cert.badge_id}
                    href={cert.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="group flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50/80 px-4 py-3 transition hover:border-teal-500/50 hover:bg-teal-50/40 dark:border-slate-800 dark:bg-slate-950/60 dark:hover:border-teal-500/40"
                  >
                    <div className="flex items-center gap-3">
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-teal-500/10 text-teal-600 dark:text-teal-400">
                        <Award aria-hidden="true" className="h-5 w-5" />
                      </div>
                      <div>
                        <p className="text-sm font-medium text-slate-900 dark:text-slate-100">
                          {cert.name}
                        </p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          {cert.issuer} · {getCredentialProviderLabel(cert.url)}
                        </p>
                      </div>
                    </div>
                    <ExternalLink
                      aria-hidden="true"
                      className="h-4 w-4 shrink-0 text-slate-400 transition group-hover:text-teal-600 dark:group-hover:text-teal-400"
                    />
                  </a>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
