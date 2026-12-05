import { api } from "./client";

export interface PublicContent {
  faqs: Record<string, { q: string; a: string }[]>;
  testimonials: Record<string, string>[];
  videos: { id: string; page: string }[];
  config: { whatsapp: string; phone: string; email: string; fssai: string; delivery_areas: string; cats_supported: boolean; reviews_live: boolean };
}

const S = "admin";
export const content = {
  /** No login needed: only what's been marked live in the console. */
  public: () => api<PublicContent>(S, "/content/public"),
};
