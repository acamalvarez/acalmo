export interface StatItem {
  value: string;
  label: string;
}

export interface SocialLink {
  name: string;
  url: string;
  icon: string;
}

export interface Certification {
  name: string;
  issuer: string;
  badge_id: string;
  url: string;
}

export interface FocusArea {
  title: string;
  description: string;
}

export interface Profile {
  name: string;
  short_name: string;
  brand: string;
  role: string;
  tagline: string;
  bio: string;
  about_paragraphs?: string[];
  focus_areas?: FocusArea[];
  location: string;
  email: string;
  phone: string;
  resume_url: string;
  about_image_url?: string;
  about_image_alt?: string;
  avatar_url: string;
  avatar_alt?: string;
  stats: StatItem[];
  socials: SocialLink[];
  certifications: Certification[];
}

export interface Project {
  id: string;
  title: string;
  description: string;
  highlights?: string[];
  url: string;
  repo_url: string;
  image: string;
  image_alt?: string;
  og_image?: string;
  status?: string;
  tags: string[];
  featured: boolean;
  active: boolean;
}

export interface Skill {
  id: string;
  name: string;
  start_date: string;
  end_date: string | null;
  subskills: string[];
  experience_label: string;
}

export interface Qualification {
  id: string;
  qualification_type: "edu" | "work";
  title: string;
  subtitle: string;
  start_date: string;
  end_date: string | null;
  description: string;
  years: string;
}

export interface Publication {
  id: string;
  title: string;
  venue: string;
  year: number | null;
  url: string;
  featured: boolean;
}

export interface PublicConfig {
  recaptcha_enabled: boolean;
  recaptcha_site_key: string;
}

export interface PortfolioData {
  profile: Profile;
  projects: Project[];
  skills: Skill[];
  educations: Qualification[];
  works: Qualification[];
  publications: Publication[];
  config: PublicConfig;
}

export interface ContactPayload {
  name: string;
  email: string;
  subject: string;
  message: string;
  captcha_token: string;
  website: string;
}

export interface ContactResponse {
  status: string;
  message: string;
}
