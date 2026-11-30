/** Cookie consent (India DPDP Act style): nothing non-essential runs until the visitor chooses.

- Necessary (always on): the site itself (passport kept on this device, cart, sign-in) and the anonymous
  live-visitor count (random per-tab id in sessionStorage, no cookie, no personal data).
- Analytics: Google Analytics 4. Marketing: Meta Pixel, Google Ads.
- Google Consent Mode v2 defaults are set to denied in index.html before anything loads; this module sends
  the update and loads each script only once its category is allowed AND its ID is configured
  (VITE_GA4_ID, VITE_META_PIXEL_ID, VITE_GADS_ID). With no IDs, nothing ever loads.
- The choice is kept for 180 days in a first-party cookie and localStorage (each wrapped in try/catch).
  Bumping VERSION asks everyone again. Withdrawing a category deletes its cookies and reloads the page so
  already-loaded scripts stop. */
export interface Choice { v: number; analytics: boolean; marketing: boolean; ts: number }

export const VERSION = 1;
const KEY = "dz_consent";
const MAX_AGE_DAYS = 180;
const MAX_AGE_MS = MAX_AGE_DAYS * 864e5;
const env = import.meta.env;
export const IDS = {
  ga4: (env.VITE_GA4_ID as string | undefined)?.trim() || "",
  metaPixel: (env.VITE_META_PIXEL_ID as string | undefined)?.trim() || "",
  googleAds: (env.VITE_GADS_ID as string | undefined)?.trim() || "",
};

type Gtag = (...args: unknown[]) => void;
type Fbq = ((...args: unknown[]) => void) & { callMethod?: (...args: unknown[]) => void; queue: unknown[][]; loaded: boolean; version: string; push: Fbq };
declare global {
  interface Window { gtag?: Gtag; fbq?: Fbq; _fbq?: Fbq }
}

function valid(x: unknown): x is Choice {
  const c = x as Choice;
  return !!c && c.v === VERSION && typeof c.analytics === "boolean" && typeof c.marketing === "boolean" && typeof c.ts === "number" && Date.now() - c.ts < MAX_AGE_MS;
}

function readCookie(): Choice | null {
  try {
    const m = document.cookie.match(/(?:^|;\s*)dz_consent=([^;]+)/);
    if (!m) return null;
    const c = JSON.parse(decodeURIComponent(m[1]));
    return valid(c) ? c : null;
  } catch {
    return null;
  }
}

/** The saved choice, or null if the visitor hasn't chosen (or it expired / the version changed). */
export function stored(): Choice | null {
  try {
    const c = JSON.parse(localStorage.getItem(KEY) || "null");
    if (valid(c)) return c;
  } catch {
    /* storage blocked: fall back to the cookie */
  }
  return readCookie();
}

function persist(c: Choice) {
  const secure = location.protocol === "https:" ? "; Secure" : "";
  try {
    document.cookie = `${KEY}=${encodeURIComponent(JSON.stringify(c))}; Max-Age=${MAX_AGE_DAYS * 86400}; Path=/; SameSite=Lax${secure}`;
  } catch {
    /* cookies blocked */
  }
  try {
    localStorage.setItem(KEY, JSON.stringify(c));
  } catch {
    /* private mode */
  }
}

const gtag: Gtag = (...args) => {
  // gtag() pushes the `arguments` object itself; Consent Mode only reads entries pushed this way.
  if (window.gtag) window.gtag(...args);
  else (window.dataLayer = window.dataLayer || []).push(args as unknown as Record<string, unknown>);
};

function loadScript(src: string) {
  const s = document.createElement("script");
  s.async = true;
  s.src = src;
  document.head.appendChild(s);
}

let gtagLoaded = false;
function loadGtag(id: string) {
  if (!gtagLoaded) {
    gtagLoaded = true;
    loadScript(`https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(id)}`);
    gtag("js", new Date());
  }
  gtag("config", id);
}

let fbLoaded = false;
let fbPath = "";
function loadMetaPixel(id: string) {
  if (fbLoaded) return;
  fbLoaded = true;
  // Meta's standard base code: calls queue until fbevents.js arrives and takes over.
  const n = function (...args: unknown[]) {
    if (n.callMethod) n.callMethod(...args);
    else n.queue.push(args);
  } as Fbq;
  n.push = n;
  n.loaded = true;
  n.version = "2.0";
  n.queue = [];
  window.fbq = n;
  if (!window._fbq) window._fbq = n;
  loadScript("https://connect.facebook.net/en_US/fbevents.js");
  n("consent", "grant");
  n("init", id);
  n("track", "PageView");
  fbPath = location.pathname;
}

const loaded = { analytics: false, marketing: false };

/** Send the Consent Mode update and load what the choice allows (idempotent). */
export function apply(c: Choice) {
  const a = c.analytics ? "granted" : "denied";
  const m = c.marketing ? "granted" : "denied";
  gtag("consent", "update", { analytics_storage: a, ad_storage: m, ad_user_data: m, ad_personalization: m });
  if (c.analytics && IDS.ga4) { loadGtag(IDS.ga4); loaded.analytics = true; }
  if (c.marketing && IDS.googleAds) { loadGtag(IDS.googleAds); loaded.marketing = true; }
  if (c.marketing && IDS.metaPixel) { loadMetaPixel(IDS.metaPixel); loaded.marketing = true; }
}

/** Delete first-party cookies set by the trackers (on this host and its parent domain). */
function clearTrackerCookies(kind: "analytics" | "marketing") {
  const re = kind === "analytics" ? /^(_ga|_gid|_gat)/ : /^(_fbp|_fbc|_gcl_|_gac_)/;
  try {
    const host = location.hostname;
    const parts = host.split(".");
    const domains = ["", host, ...(parts.length > 2 ? ["." + parts.slice(-2).join(".")] : ["." + host])];
    document.cookie.split(";").map((x) => x.split("=")[0].trim()).filter((n) => re.test(n)).forEach((n) => {
      domains.forEach((d) => { document.cookie = `${n}=; Max-Age=0; Path=/${d ? `; Domain=${d}` : ""}`; });
    });
  } catch {
    /* ignore */
  }
}

const subs = new Set<() => void>();
/** Save the visitor's choice, apply it, and stop anything they withdrew. */
export function choose(analytics: boolean, marketing: boolean) {
  const prev = stored();
  const c: Choice = { v: VERSION, analytics, marketing, ts: Date.now() };
  persist(c);
  apply(c);
  const withdrew = (prev?.analytics && !analytics) || (prev?.marketing && !marketing);
  if (prev?.analytics && !analytics) clearTrackerCookies("analytics");
  if (prev?.marketing && !marketing) clearTrackerCookies("marketing");
  subs.forEach((f) => f());
  // Scripts already running can't be unloaded: a reload starts clean with the new (denied) defaults.
  if (withdrew && ((!analytics && loaded.analytics) || (!marketing && loaded.marketing))) window.setTimeout(() => location.reload(), 150);
}

/** "Cookie settings" (footer) reopens the preferences. */
const openers = new Set<() => void>();
export function openSettings() {
  openers.forEach((f) => f());
}
export function onOpenSettings(f: () => void) {
  openers.add(f);
  return () => { openers.delete(f); };
}
export function onChange(f: () => void) {
  subs.add(f);
  return () => { subs.delete(f); };
}

/** SPA page view for the Meta Pixel (GA4 tracks history changes itself). */
export function pageView(path: string) {
  if (!fbLoaded || !window.fbq || path === fbPath) return;
  fbPath = path;
  window.fbq("track", "PageView");
}

/** On start: re-apply a saved choice so returning visitors don't see the banner again. */
export function init() {
  const c = stored();
  if (c) apply(c);
  return c;
}
