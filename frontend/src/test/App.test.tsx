import { act, fireEvent, render, renderHook, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { About } from "../components/About";
import { ChatbotWidget } from "../components/ChatbotWidget";
import { ContactForm } from "../components/ContactForm";
import { ErrorBoundary } from "../components/ErrorBoundary";
import { Hero } from "../components/Hero";
import { ProjectDetail } from "../components/ProjectDetail";
import { Projects } from "../components/Projects";
import { Qualifications } from "../components/Qualifications";
import { Skills } from "../components/Skills";
import { render as renderSsr } from "../entry-server";
import { useChatStream } from "../hooks/useChatStream";
import { useRecaptcha } from "../hooks/useRecaptcha";
import type { PortfolioData, Profile, Project, PublicConfig, Qualification, Skill } from "../types/api";

const MOCK_PROFILE: Profile = {
  name: "Andrés Álvarez",
  short_name: "Andrés Álvarez M",
  brand: "acalmo",
  role: "Python Engineer",
  tagline: "Building resilient Python systems.",
  bio: "Experienced backend engineer.",
  about_paragraphs: [
    "Experienced backend engineer.",
    "Ph.D. in Chemical Engineering transitioning analytical rigor to cloud and AI systems.",
  ],
  focus_areas: [
    {
      title: "Backend & API Architecture",
      description: "Production Python microservices with FastAPI and Django.",
    },
    {
      title: "Google Cloud & AI Systems",
      description: "Cloud Run deployments and Vertex AI workflows.",
    },
  ],
  location: "Medellín, Colombia",
  email: "hi@acalmo.me",
  phone: "",
  resume_url: "/pdf/resume-acam.pdf",
  about_image_url: "",
  avatar_url: "/img/about.webp",
  stats: [],
  socials: [],
  certifications: [],
};

const MOCK_CONFIG: PublicConfig = {
  recaptcha_enabled: false,
  recaptcha_site_key: "",
};

const MOCK_SKILLS: Skill[] = [
  {
    id: "backend",
    name: "Backend Engineering",
    start_date: "2020-01-01",
    end_date: null,
    subskills: ["Python", "FastAPI"],
    experience_label: "More than 6 years",
  },
  {
    id: "cloud",
    name: "Cloud & DevOps",
    start_date: "2021-01-01",
    end_date: null,
    subskills: ["GCP", "Docker"],
    experience_label: "More than 5 years",
  },
];

const MOCK_WORKS: Qualification[] = [
  {
    id: "w1",
    qualification_type: "work",
    title: "Python Software Engineer",
    subtitle: "Globant",
    start_date: "2021-05-31",
    end_date: null,
    description: "Building Python services.",
    years: "2021 - Present",
  },
];

const MOCK_EDUCATIONS: Qualification[] = [
  {
    id: "e1",
    qualification_type: "edu",
    title: "Ph.D. in Chemical Engineering",
    subtitle: "Universidad de Antioquia",
    start_date: "2015-07-01",
    end_date: "2020-12-01",
    description: "Catalysis research.",
    years: "2015 - 2020",
  },
];

const MOCK_PORTFOLIO: PortfolioData = {
  profile: MOCK_PROFILE,
  projects: [],
  skills: MOCK_SKILLS,
  works: MOCK_WORKS,
  educations: MOCK_EDUCATIONS,
  publications: [],
  config: MOCK_CONFIG,
};

afterEach(() => {
  vi.restoreAllMocks();
  window.localStorage.clear();
  document.documentElement.classList.remove("dark");
  document.getElementById("portfolio-data")?.remove();
  document.getElementById("google-recaptcha-v3")?.remove();
  delete window.grecaptcha;
});

describe("ContactForm", () => {
  it("renders inline validation errors on empty submit", async () => {
    render(<ContactForm profile={MOCK_PROFILE} config={MOCK_CONFIG} />);
    fireEvent.click(screen.getByRole("button", { name: /send message/i }));

    expect(await screen.findByText(/please enter your name/i)).toBeInTheDocument();
    expect(screen.getByText(/please enter a valid email address/i)).toBeInTheDocument();
    expect(screen.getByLabelText("Name")).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByLabelText("Name")).toHaveAttribute("aria-describedby", "contact-name-error");
  });

  it("submits valid payload and displays success banner", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ status: "ok", message: "Message sent successfully!" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    render(<ContactForm profile={MOCK_PROFILE} config={MOCK_CONFIG} />);
    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Jane" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "jane@example.com" } });
    fireEvent.change(screen.getByLabelText("Subject"), { target: { value: "Hello" } });
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "Great portfolio!" } });
    fireEvent.click(screen.getByRole("button", { name: /send message/i }));

    expect(await screen.findByText("Message sent successfully!")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/contact",
      expect.objectContaining({ method: "POST" }),
    );
    fetchMock.mockRestore();
  });

  it("renders FastAPI 422 array validation details without crashing", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          detail: [{ type: "value_error", loc: ["body", "email"], msg: "value is not a valid email address" }],
        }),
        { status: 422, headers: { "Content-Type": "application/json" } },
      ),
    );

    render(<ContactForm profile={MOCK_PROFILE} config={MOCK_CONFIG} />);
    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Jane" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "jane@example.com" } });
    fireEvent.change(screen.getByLabelText("Subject"), { target: { value: "Hello" } });
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "Test message" } });
    fireEvent.click(screen.getByRole("button", { name: /send message/i }));

    expect(await screen.findByText(/value is not a valid email address/i)).toBeInTheDocument();
    fetchMock.mockRestore();
  });

  it("defers reCAPTCHA script injection until the user interacts with the form", () => {
    render(
      <ContactForm
        profile={MOCK_PROFILE}
        config={{ recaptcha_enabled: true, recaptcha_site_key: "test-site-key" }}
      />,
    );

    expect(document.getElementById("google-recaptcha-v3")).toBeNull();

    fireEvent.focus(screen.getByLabelText("Name"));
    const script = document.getElementById("google-recaptcha-v3") as HTMLScriptElement | null;
    expect(script).not.toBeNull();
    expect(script?.src).toContain("render=test-site-key");
  });

  it("trims surrounding spaces on email validation and prevents duplicate in-flight submits", async () => {
    let resolveFetch!: (value: Response) => void;
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveFetch = resolve;
        }),
    );

    render(<ContactForm profile={MOCK_PROFILE} config={MOCK_CONFIG} />);
    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Jane" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "  jane@example.com  " } });
    fireEvent.change(screen.getByLabelText("Subject"), { target: { value: "Hello" } });
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "Hi there" } });

    const form = screen.getByLabelText("Name").closest("form")!;
    fireEvent.submit(form);
    fireEvent.submit(form);

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(1);
    });
    const sentBody = JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body)) as { email: string };
    expect(sentBody.email).toBe("jane@example.com");

    resolveFetch(
      new Response(JSON.stringify({ status: "ok", message: "Message sent successfully!" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    expect(await screen.findByText("Message sent successfully!")).toBeInTheDocument();
  });
});

describe("ChatbotWidget", () => {
  it("renders only the launcher button when closed without mounting the dialog", () => {
    render(<ChatbotWidget open={false} onOpenChange={() => {}} />);
    expect(screen.getByRole("button", { name: /open digital twin chat/i })).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("streams response safely without executing raw HTML", async () => {
    const encoder = new TextEncoder();
    const stream = new ReadableStream({
      start(controller) {
        controller.enqueue(
          encoder.encode(
            "Hello **world** <script>alert(1)</script> ![px](https://evil.example/p.png) [Site](https://acalmo.me)",
          ),
        );
        controller.close();
      },
    });

    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(stream, { status: 200 }),
    );

    render(<ChatbotWidget open={true} onOpenChange={() => {}} />);
    const input = await screen.findByPlaceholderText(/ask about skills/i, undefined, {
      timeout: 5000,
    });
    fireEvent.change(input, { target: { value: "Hi" } });
    fireEvent.submit(input.closest("form")!);

    await waitFor(() => {
      expect(screen.getByText(/world/i)).toBeInTheDocument();
    });
    expect(document.querySelector("script")).toBeNull();
    expect(document.querySelector("img")).toBeNull();
    const link = screen.getByRole("link", { name: "Site" });
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
    fetchMock.mockRestore();
  });

  it("handles mid-stream errors by updating the existing bubble without duplicating keys", async () => {
    const consoleError = vi.spyOn(console, "error").mockImplementation(() => {});
    const encoder = new TextEncoder();
    let reads = 0;
    const stream = new ReadableStream({
      pull(controller) {
        reads += 1;
        if (reads === 1) {
          controller.enqueue(encoder.encode("Partial text"));
        } else {
          controller.error(new Error("Network dropped"));
        }
      },
    });

    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(stream, { status: 200 }),
    );

    render(<ChatbotWidget open={true} onOpenChange={() => {}} />);
    const input = await screen.findByPlaceholderText(/ask about skills/i, undefined, {
      timeout: 5000,
    });
    fireEvent.change(input, { target: { value: "Tell me more" } });
    fireEvent.submit(input.closest("form")!);

    expect(await screen.findByText(/connection interrupted/i)).toBeInTheDocument();
    expect(screen.getByText(/partial text/i)).toBeInTheDocument();
    expect(consoleError).not.toHaveBeenCalled();
    fetchMock.mockRestore();
    consoleError.mockRestore();
  });

  it("decodes split multi-byte UTF-8 characters cleanly across stream chunks", async () => {
    const bytes = new TextEncoder().encode("Andrés");
    const splitAt = 5; // Splits the 2-byte UTF-8 sequence for 'é'
    const stream = new ReadableStream({
      start(controller) {
        controller.enqueue(bytes.slice(0, splitAt));
        controller.enqueue(bytes.slice(splitAt));
        controller.close();
      },
    });

    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(stream, { status: 200 }),
    );

    render(<ChatbotWidget open={true} onOpenChange={() => {}} />);
    const input = await screen.findByPlaceholderText(/ask about skills/i, undefined, {
      timeout: 5000,
    });
    fireEvent.change(input, { target: { value: "Who are you?" } });
    fireEvent.submit(input.closest("form")!);

    expect(await screen.findByText("Andrés")).toBeInTheDocument();
    fetchMock.mockRestore();
  });

  it("closes when Escape is pressed and shows a helpful message on 429", async () => {
    const onOpenChange = vi.fn();
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(new Response("Too many requests", { status: 429 }));

    render(<ChatbotWidget open={true} onOpenChange={onOpenChange} />);
    expect(await screen.findByRole("dialog")).toBeInTheDocument();

    const input = screen.getByPlaceholderText(/ask about skills/i);
    fireEvent.change(input, { target: { value: "Rate limit test" } });
    fireEvent.submit(input.closest("form")!);

    expect(await screen.findByText(/too quickly/i)).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("sends twin_chat reCAPTCHA token when enabled and displays 400 error details", async () => {
    const executeMock = vi.fn().mockResolvedValue("twin-token-123");
    window.grecaptcha = {
      ready: (cb) => cb(),
      execute: executeMock,
    };

    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "reCAPTCHA verification failed. Please try again." }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      }),
    );

    render(
      <ChatbotWidget
        open={true}
        onOpenChange={() => {}}
        config={{ recaptcha_enabled: true, recaptcha_site_key: "chat-site-key" }}
      />,
    );

    const input = await screen.findByPlaceholderText(/ask about skills/i, undefined, {
      timeout: 5000,
    });
    fireEvent.change(input, { target: { value: "Hello twin" } });
    fireEvent.submit(input.closest("form")!);

    expect(
      await screen.findByText(/reCAPTCHA verification failed\. Please try again\./i),
    ).toBeInTheDocument();
    expect(executeMock).toHaveBeenCalledWith("chat-site-key", { action: "twin_chat" });
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/twin/chat",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ message: "Hello twin", captcha_token: "twin-token-123" }),
      }),
    );
  });
});

describe("useRecaptcha", () => {
  it("removes failed script tags and recovers on retry", async () => {
    const { result } = renderHook(() => useRecaptcha(true, "retry-key", { loadTimeoutMs: 200 }));

    let firstLoad: Promise<void> | undefined;
    act(() => {
      firstLoad = result.current.load();
    });

    const firstScript = document.getElementById("google-recaptcha-v3") as HTMLScriptElement | null;
    expect(firstScript).not.toBeNull();
    fireEvent.error(firstScript!);
    await firstLoad;

    expect(document.getElementById("google-recaptcha-v3")).toBeNull();

    let secondLoad: Promise<void> | undefined;
    act(() => {
      secondLoad = result.current.load();
    });

    const secondScript = document.getElementById("google-recaptcha-v3") as HTMLScriptElement | null;
    expect(secondScript).not.toBeNull();
    window.grecaptcha = {
      ready: (cb) => cb(),
      execute: vi.fn().mockResolvedValue("recovered-token"),
    };
    fireEvent.load(secondScript!);
    await secondLoad;

    const token = await result.current.execute("contact");
    expect(token).toBe("recovered-token");
  });

  it("replaces stale script tags without deadlocking and times out hung execute calls", async () => {
    const stale = document.createElement("script");
    stale.id = "google-recaptcha-v3";
    stale.src = "https://www.google.com/recaptcha/api.js?render=stale-key";
    document.head.appendChild(stale);

    const { result } = renderHook(() =>
      useRecaptcha(true, "stale-key", { loadTimeoutMs: 50, executeTimeoutMs: 50 }),
    );

    const emptyToken = await result.current.execute("contact");
    expect(emptyToken).toBe("");
    expect(document.getElementById("google-recaptcha-v3")).toBeNull();

    window.grecaptcha = {
      ready: () => {
        // Intentionally never invokes callback to verify timeout guard.
      },
      execute: vi.fn(),
    };
    const hungToken = await result.current.execute("contact");
    expect(hungToken).toBe("");
  });
});

describe("Qualifications & Skills", () => {
  it("keeps both Work and Education panels in the DOM and toggles hidden attribute", () => {
    render(<Qualifications works={MOCK_WORKS} educations={MOCK_EDUCATIONS} />);

    const workPanel = document.getElementById("panel-work")!;
    const eduPanel = document.getElementById("panel-edu")!;
    expect(workPanel).not.toHaveAttribute("hidden");
    expect(eduPanel).toHaveAttribute("hidden");
    expect(screen.getByText("Python Software Engineer")).toBeInTheDocument();
    expect(eduPanel).toHaveTextContent("Ph.D. in Chemical Engineering");

    fireEvent.click(screen.getByRole("tab", { name: /education/i }));
    expect(workPanel).toHaveAttribute("hidden");
    expect(eduPanel).not.toHaveAttribute("hidden");
  });

  it("expands all skill groups by default and toggles each independently", () => {
    render(<Skills skills={MOCK_SKILLS} />);
    const backendBtn = screen.getByRole("button", { name: /backend engineering/i });
    const cloudBtn = screen.getByRole("button", { name: /cloud & devops/i });

    expect(backendBtn).toHaveAttribute("aria-expanded", "true");
    expect(cloudBtn).toHaveAttribute("aria-expanded", "true");

    fireEvent.click(backendBtn);
    expect(backendBtn).toHaveAttribute("aria-expanded", "false");
    expect(cloudBtn).toHaveAttribute("aria-expanded", "true");
  });
});

describe("Projects", () => {
  const MOCK_PROJECTS: Project[] = [
    {
      id: "salary-calculator",
      title: "Colombian Payroll Calculator & Shift-Cost Optimizer",
      description:
        '100% client-side web app for calculating Colombian payroll (2015–2027) across weekly, 10-day, biweekly, and monthly periods, plus a "What-If" shift-cost optimizer comparing employer cost and take-home pay.',
      highlights: [
        "Pure, framework-agnostic payroll & shift-simulation engine backed by 51 automated node:test unit tests.",
        "Full Colombian labor-law rules (2015–2027).",
      ],
      url: "https://salario.acalmo.me/",
      repo_url: "https://github.com/acamalvarez/calculadora-salario",
      image: "/img/salary_calculator.webp",
      status: "Live Web App",
      tags: ["React 19", "Vite", "Tailwind CSS v4", "JavaScript", "Node.js (node:test)"],
      featured: true,
      active: true,
    },
    {
      id: "lunarlab",
      title: "LunarLab",
      description: "Full-stack web application.",
      url: "https://github.com/acamalvarez/lunarlab",
      repo_url: "https://github.com/acamalvarez/lunarlab",
      image: "/img/lunarlab.webp",
      status: "Open Source",
      tags: ["Python", "Dash"],
      featured: true,
      active: true,
    },
  ];

  it("renders lead featured project first with crawlable SEO links (no nofollow), highlights, and case-study link", () => {
    render(<Projects projects={MOCK_PROJECTS} />);

    const headings = screen.getAllByRole("heading", { level: 3 });
    expect(headings[0]).toHaveTextContent("Colombian Payroll Calculator & Shift-Cost Optimizer");
    expect(headings[1]).toHaveTextContent("LunarLab");

    expect(
      screen.getByText(/51 automated node:test unit tests/i),
    ).toBeInTheDocument();

    const titleLink = screen.getByRole("link", {
      name: "Colombian Payroll Calculator & Shift-Cost Optimizer",
    });
    expect(titleLink).toHaveAttribute("href", "https://salario.acalmo.me/");
    expect(titleLink).toHaveAttribute("target", "_blank");
    expect(titleLink).toHaveAttribute("rel", "noopener noreferrer");
    expect(titleLink.getAttribute("rel")).not.toContain("nofollow");

    const viewLinks = screen.getAllByRole("link", { name: /view project/i });
    expect(viewLinks[0]).toHaveAttribute("href", "https://salario.acalmo.me/");
    expect(viewLinks[0]).toHaveAttribute("target", "_blank");
    expect(viewLinks[0]).toHaveAttribute("rel", "noopener noreferrer");
    expect(viewLinks[0].getAttribute("rel")).not.toContain("nofollow");

    const codeLinks = screen.getAllByRole("link", { name: /code/i });
    expect(codeLinks).toHaveLength(1);
    expect(codeLinks[0]).toHaveAttribute(
      "href",
      "https://github.com/acamalvarez/calculadora-salario",
    );
    expect(codeLinks[0]).toHaveAttribute("target", "_blank");
    expect(codeLinks[0]).toHaveAttribute("rel", "noopener noreferrer");

    const caseStudyLinks = screen.getAllByRole("link", { name: /case study/i });
    expect(caseStudyLinks).toHaveLength(2);
    expect(caseStudyLinks[0]).toHaveAttribute("href", "/projects/salary-calculator");
    expect(caseStudyLinks[1]).toHaveAttribute("href", "/projects/lunarlab");
  });

  it("renders ProjectDetail with breadcrumbs, highlights, and appropriate CTAs for deployed vs open-source projects", () => {
    const onNavigate = vi.fn();
    const { rerender } = render(
      <ProjectDetail
        project={MOCK_PROJECTS[0]}
        otherProjects={[MOCK_PROJECTS[1]]}
        profile={MOCK_PROFILE}
        onNavigate={onNavigate}
        onOpenChat={() => {}}
      />,
    );

    expect(screen.getByRole("navigation", { name: "Breadcrumb" })).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: MOCK_PROJECTS[0].title }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /launch live app/i })).toHaveAttribute(
      "href",
      "https://salario.acalmo.me/",
    );
    expect(screen.getByRole("link", { name: /view source code/i })).toHaveAttribute(
      "href",
      "https://github.com/acamalvarez/calculadora-salario",
    );
    expect(screen.getByText(/51 automated node:test unit tests/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("link", { name: /back to portfolio/i }));
    expect(onNavigate).toHaveBeenCalledWith("/");

    rerender(
      <ProjectDetail
        project={MOCK_PROJECTS[1]}
        otherProjects={[MOCK_PROJECTS[0]]}
        profile={MOCK_PROFILE}
        onNavigate={onNavigate}
        onOpenChat={() => {}}
      />,
    );
    expect(screen.getByRole("link", { name: /view on github/i })).toHaveAttribute(
      "href",
      "https://github.com/acamalvarez/lunarlab",
    );
    expect(screen.queryByRole("link", { name: /launch live app/i })).toBeNull();
  });

  it("renders About section with narrative paragraphs and focus-area cards without duplicate image, and Hero with single about.webp portrait", () => {
    const { unmount } = render(<About profile={MOCK_PROFILE} />);
    expect(
      screen.getByText(/transitioning analytical rigor to cloud and ai systems/i),
    ).toBeInTheDocument();
    expect(screen.getByText("Backend & API Architecture")).toBeInTheDocument();
    expect(screen.getByText("Google Cloud & AI Systems")).toBeInTheDocument();
    expect(document.querySelector("img")).toBeNull();
    unmount();

    render(<Hero profile={MOCK_PROFILE} onOpenChat={() => {}} />);
    const avatar = screen.getByRole("img");
    expect(avatar).toHaveAttribute("src", "/img/about.webp");
  });

  it("prerenders full home and project detail HTML via SSR entry point", () => {
    const ssrData: PortfolioData = { ...MOCK_PORTFOLIO, projects: MOCK_PROJECTS };

    const homeHtml = renderSsr(ssrData, "/");
    expect(homeHtml).toContain("<h1");
    expect(homeHtml).toContain("Andrés Álvarez");
    expect(homeHtml).toContain("Backend &amp; API Architecture");
    expect(homeHtml).toContain("Ph.D. in Chemical Engineering");
    expect(homeHtml).toContain("/img/about.webp");
    expect(homeHtml).not.toContain("perfil.webp");
    expect(homeHtml).toContain("/projects/salary-calculator");

    const projectHtml = renderSsr(ssrData, "/projects/salary-calculator");
    expect(projectHtml).toContain("Colombian Payroll Calculator");
    expect(projectHtml).toContain("Key Highlights");
    expect(projectHtml).toContain("Launch Live App");
  });
});

describe("App & Theme", () => {
  it("renders error banner with retry button when portfolio fetch fails", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response("Server error", { status: 500 }))
      .mockResolvedValueOnce(
        new Response(JSON.stringify(MOCK_PORTFOLIO), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );

    render(<App />);
    expect(await screen.findByText(/unable to load portfolio data/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /try again/i }));
    expect(await screen.findByRole("heading", { level: 1, name: /andrés álvarez/i })).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("hydrates synchronously from bootstrapped HTML data without fetching /api/v1/portfolio", () => {
    const bootstrap = document.createElement("script");
    bootstrap.id = "portfolio-data";
    bootstrap.type = "application/json";
    bootstrap.textContent = JSON.stringify(MOCK_PORTFOLIO);
    document.body.appendChild(bootstrap);

    const fetchMock = vi.spyOn(globalThis, "fetch");
    render(<App />);

    expect(screen.getByRole("heading", { level: 1, name: /andrés álvarez/i })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /publications/i })).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("displays accurate credential provider labels per certification URL", () => {
    render(
      <Hero
        profile={{
          ...MOCK_PROFILE,
          certifications: [
            {
              name: "GCP ML Engineer",
              issuer: "Google Cloud",
              badge_id: "b1",
              url: "https://www.credly.com/badges/b1",
            },
            {
              name: "Databricks Data Engineer",
              issuer: "Databricks",
              badge_id: "b2",
              url: "https://www.credential.net/b2",
            },
          ],
        }}
        onOpenChat={() => {}}
      />,
    );

    expect(screen.getByText("Google Cloud · Credly Badge")).toBeInTheDocument();
    expect(screen.getByText("Databricks · Accredible Credential")).toBeInTheDocument();
  });

  it("renders loaded portfolio and toggles dark theme with localStorage persistence", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify(MOCK_PORTFOLIO), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: /andrés álvarez/i })).toBeInTheDocument();

    const toggle = screen.getByRole("button", { name: /toggle dark mode/i });
    fireEvent.click(toggle);
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(window.localStorage.getItem("acalmo-theme")).toBe("dark");
  });

  it("renders and toggles theme safely when localStorage throws", async () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new DOMException("Access denied", "SecurityError");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("Access denied", "SecurityError");
    });
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify(MOCK_PORTFOLIO), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: /andrés álvarez/i })).toBeInTheDocument();

    const toggle = screen.getByRole("button", { name: /toggle dark mode/i });
    fireEvent.click(toggle);
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });

  it("renders ErrorBoundary fallback when a child throws", () => {
    const consoleError = vi.spyOn(console, "error").mockImplementation(() => {});
    function Boom(): never {
      throw new Error("boom");
    }

    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>,
    );
    expect(screen.getByRole("alert")).toHaveTextContent(/something went wrong/i);
    expect(screen.getByRole("button", { name: /reload page/i })).toBeInTheDocument();
    consoleError.mockRestore();
  });
});

describe("useChatStream resilience", () => {
  it("shows fallback text instead of empty bubble when stream closes with no content", async () => {
    const emptyStream = new ReadableStream({
      start(controller) {
        controller.close();
      },
    });
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(new Response(emptyStream, { status: 200 }));

    const { result } = renderHook(() => useChatStream());
    await act(async () => {
      await result.current.sendMessage("Empty test");
    });

    const lastMsg = result.current.messages[result.current.messages.length - 1];
    expect(lastMsg.sender).toBe("bot");
    expect(lastMsg.content).toMatch(/temporarily unavailable/i);
    expect(result.current.streaming).toBe(false);
  });

  it("keeps streaming state intact when a new message starts right after stop()", async () => {
    let releaseSecond!: () => void;
    const secondReady = new Promise<void>((resolve) => {
      releaseSecond = resolve;
    });

    vi.spyOn(globalThis, "fetch")
      .mockImplementationOnce(
        (_input, init) =>
          new Promise((_resolve, reject) => {
            init?.signal?.addEventListener("abort", () => {
              reject(new DOMException("Aborted", "AbortError"));
            });
          }),
      )
      .mockImplementationOnce(async () => {
        const encoder = new TextEncoder();
        const stream = new ReadableStream({
          async start(controller) {
            await secondReady;
            controller.enqueue(encoder.encode("Second answer"));
            controller.close();
          },
        });
        return new Response(stream, { status: 200 });
      });

    const { result } = renderHook(() => useChatStream());

    let firstPromise!: Promise<void>;
    let secondPromise!: Promise<void>;
    act(() => {
      firstPromise = result.current.sendMessage("First");
    });
    act(() => {
      result.current.stop();
      secondPromise = result.current.sendMessage("Second");
    });

    await act(async () => {
      await firstPromise;
    });
    expect(result.current.streaming).toBe(true);

    await act(async () => {
      releaseSecond();
      await secondPromise;
    });
    expect(result.current.streaming).toBe(false);
    expect(result.current.messages[result.current.messages.length - 1].content).toBe(
      "Second answer",
    );
  });
});
