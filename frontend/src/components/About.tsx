import type { Profile } from "../types/api";
import { ResponsiveImage } from "./ResponsiveImage";
import { Section } from "./Section";

interface AboutProps {
  profile: Profile;
}

export function About({ profile }: AboutProps) {
  return (
    <Section id="about" eyebrow="01 / About" title="About Me">
      <div className="grid items-center gap-10 md:grid-cols-12">
        <div className="md:col-span-5">
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white p-2 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <ResponsiveImage
              src={profile.about_image_url}
              alt={profile.about_image_alt || `Photo of ${profile.name}`}
              loading="lazy"
              decoding="async"
              width={560}
              height={560}
              sizes="(max-width: 768px) 100vw, 440px"
              className="aspect-square w-full rounded-xl object-cover"
            />
          </div>
        </div>

        <div className="md:col-span-7">
          <p className="text-base leading-relaxed text-slate-600 sm:text-lg dark:text-slate-300">
            {profile.bio}
          </p>

          {profile.stats.length > 0 && (
            <div className="mt-8 grid grid-cols-3 gap-4">
              {profile.stats.map((stat) => (
                <div
                  key={stat.label}
                  className="rounded-2xl border border-slate-200 bg-white p-4 text-center shadow-xs dark:border-slate-800 dark:bg-slate-900/70"
                >
                  <div className="text-2xl font-bold text-teal-600 sm:text-3xl dark:text-teal-400">
                    {stat.value}
                  </div>
                  <div className="mt-1 text-xs font-medium text-slate-500 dark:text-slate-400">
                    {stat.label}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Section>
  );
}
