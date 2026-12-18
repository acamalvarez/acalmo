import { CheckCircle2, Loader2, Mail, MapPin, Phone, Send } from "lucide-react";
import { type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { useRecaptcha } from "../hooks/useRecaptcha";
import type { ContactPayload, ContactResponse, Profile, PublicConfig } from "../types/api";
import { Section } from "./Section";

interface ContactFormProps {
  profile: Profile;
  config: PublicConfig;
}

interface FieldErrors {
  name?: string;
  email?: string;
  subject?: string;
  message?: string;
}

interface ApiResponseBody extends Partial<ContactResponse> {
  detail?: string | Array<{ msg?: string }>;
}

const INPUT_CLASS =
  "w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-900 outline-none transition focus:border-teal-500 focus:ring-2 focus:ring-teal-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white";

function extractErrorMessage(detail: ApiResponseBody["detail"]): string | null {
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail)) {
    const firstMsg = detail.find((item) => typeof item?.msg === "string")?.msg;
    if (firstMsg) return firstMsg;
  }
  return null;
}

interface FormFieldProps {
  id: string;
  label: string;
  error?: string;
  className?: string;
  children: ReactNode;
}

function FormField({ id, label, error, className, children }: FormFieldProps) {
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-xs font-semibold text-slate-700 dark:text-slate-300">
        {label}
      </label>
      {children}
      {error && (
        <p id={`${id}-error`} role="alert" className="mt-1 text-xs text-rose-600 dark:text-rose-400">
          {error}
        </p>
      )}
    </div>
  );
}

export function ContactForm({ profile, config }: ContactFormProps) {
  const { load: loadRecaptcha, execute } = useRecaptcha(
    config.recaptcha_enabled,
    config.recaptcha_site_key,
  );
  const sectionRef = useRef<HTMLElement | null>(null);
  const submittingRef = useRef(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [subject, setSubject] = useState("");
  const [message, setMessage] = useState("");
  const [website, setWebsite] = useState(""); // Honeypot field
  const [errors, setErrors] = useState<FieldErrors>({});
  const [submitting, setSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    if (!config.recaptcha_enabled || !config.recaptcha_site_key) return;
    if (typeof IntersectionObserver === "undefined") return;
    const node = sectionRef.current;
    if (!node) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          void loadRecaptcha();
          observer.disconnect();
        }
      },
      { rootMargin: "200px" },
    );

    observer.observe(node);
    return () => observer.disconnect();
  }, [config.recaptcha_enabled, config.recaptcha_site_key, loadRecaptcha]);

  const validate = (): FieldErrors => {
    const next: FieldErrors = {};
    const trimmedEmail = email.trim();
    if (!name.trim()) next.name = "Please enter your name.";
    if (!trimmedEmail || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      next.email = "Please enter a valid email address.";
    }
    if (!subject.trim()) next.subject = "Please enter a subject.";
    if (!message.trim()) next.message = "Please enter a message.";
    return next;
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submittingRef.current) return;
    setStatusMessage(null);

    const validationErrors = validate();
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    submittingRef.current = true;
    setSubmitting(true);
    try {
      const captchaToken = await execute("contact");
      const payload: ContactPayload = {
        name: name.trim(),
        email: email.trim(),
        subject: subject.trim(),
        message: message.trim(),
        captcha_token: captchaToken,
        website,
      };
      const response = await fetch("/api/v1/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const body = (await response.json().catch(() => ({}))) as ApiResponseBody;

      if (!response.ok) {
        const errorText =
          response.status === 429
            ? "Too many submissions. Please wait a minute before trying again."
            : extractErrorMessage(body.detail) ?? "Something went wrong. Please try again.";
        setStatusMessage({ type: "error", text: errorText });
        return;
      }

      setStatusMessage({ type: "success", text: body.message || "Message sent successfully!" });
      setName("");
      setEmail("");
      setSubject("");
      setMessage("");
      setWebsite("");
    } catch {
      setStatusMessage({
        type: "error",
        text: "Network error. Please try again or email directly.",
      });
    } finally {
      submittingRef.current = false;
      setSubmitting(false);
    }
  };

  return (
    <Section ref={sectionRef} id="contact" eyebrow="06 / Contact" title="Get in Touch">
      <div className="grid gap-10 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-5">
          <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            Interested in collaborating, discussing a Python/Cloud engineering role, or building an AI
            application? Drop a message and I&apos;ll get back to you promptly.
          </p>

          <div className="space-y-3 pt-2">
            <a
              href={`mailto:${profile.email}`}
              className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-white p-4 transition hover:border-teal-500/40 dark:border-slate-800 dark:bg-slate-900/70"
            >
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-500/10 text-teal-600 dark:text-teal-400">
                <Mail className="h-5 w-5" />
              </span>
              <div>
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Email</p>
                <p className="text-sm font-semibold text-slate-900 dark:text-white">{profile.email}</p>
              </div>
            </a>

            {profile.phone && (
              <div className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-500/10 text-teal-600 dark:text-teal-400">
                  <Phone className="h-5 w-5" />
                </span>
                <div>
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Phone</p>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">{profile.phone}</p>
                </div>
              </div>
            )}

            <div className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900/70">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-500/10 text-teal-600 dark:text-teal-400">
                <MapPin className="h-5 w-5" />
              </span>
              <div>
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Location</p>
                <p className="text-sm font-semibold text-slate-900 dark:text-white">{profile.location}</p>
              </div>
            </div>
          </div>
        </div>

        <form
          onSubmit={handleSubmit}
          onFocus={() => void loadRecaptcha()}
          noValidate
          className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8 lg:col-span-7 dark:border-slate-800 dark:bg-slate-900/70"
        >
          {/* Hidden honeypot */}
          <div className="hidden" aria-hidden="true">
            <label htmlFor="contact-website">Website</label>
            <input
              id="contact-website"
              name="website"
              type="text"
              tabIndex={-1}
              autoComplete="off"
              value={website}
              onChange={(e) => setWebsite(e.target.value)}
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <FormField id="contact-name" label="Name" error={errors.name}>
              <input
                id="contact-name"
                type="text"
                autoComplete="name"
                maxLength={63}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Jane Doe"
                aria-invalid={Boolean(errors.name)}
                aria-describedby={errors.name ? "contact-name-error" : undefined}
                className={INPUT_CLASS}
              />
            </FormField>

            <FormField id="contact-email" label="Email" error={errors.email}>
              <input
                id="contact-email"
                type="email"
                autoComplete="email"
                maxLength={254}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="jane@company.com"
                aria-invalid={Boolean(errors.email)}
                aria-describedby={errors.email ? "contact-email-error" : undefined}
                className={INPUT_CLASS}
              />
            </FormField>
          </div>

          <FormField id="contact-subject" label="Subject" error={errors.subject} className="mt-4">
            <input
              id="contact-subject"
              type="text"
              maxLength={127}
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="Let's build something together"
              aria-invalid={Boolean(errors.subject)}
              aria-describedby={errors.subject ? "contact-subject-error" : undefined}
              className={INPUT_CLASS}
            />
          </FormField>

          <FormField id="contact-message" label="Message" error={errors.message} className="mt-4">
            <textarea
              id="contact-message"
              rows={5}
              maxLength={5000}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="Tell me about your project or inquiry..."
              aria-invalid={Boolean(errors.message)}
              aria-describedby={errors.message ? "contact-message-error" : undefined}
              className={`${INPUT_CLASS} resize-y`}
            />
          </FormField>

          {statusMessage && (
            <div
              role="alert"
              className={`mt-4 flex items-center gap-2 rounded-xl px-4 py-3 text-sm font-medium ${
                statusMessage.type === "success"
                  ? "border border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                  : "border border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300"
              }`}
            >
              {statusMessage.type === "success" && <CheckCircle2 className="h-4 w-4 shrink-0" />}
              <span>{statusMessage.text}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="mt-6 inline-flex items-center justify-center gap-2 rounded-xl bg-teal-600 px-6 py-3 text-sm font-semibold text-white shadow-sm shadow-teal-600/20 transition hover:bg-teal-500 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Sending...
              </>
            ) : (
              <>
                Send Message
                <Send className="h-4 w-4" />
              </>
            )}
          </button>
        </form>
      </div>
    </Section>
  );
}
