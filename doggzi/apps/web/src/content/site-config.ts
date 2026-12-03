// Site config. Contact details come from env (VITE_*) so they are never hard-coded in a component.
// Replace the placeholders before launch.
const env = import.meta.env;

export const SITE = {
  company: "Doggzi Private Limited",
  city: "Gurgaon, Haryana",
  serviceArea: "Serving dogs & cats across Delhi NCR",
  /** digits only, used for wa.me links. */
  whatsapp: (env.VITE_WHATSAPP as string) || "919599767528",
  email: (env.VITE_SUPPORT_EMAIL as string) || "support@doggzi.com",
  phone: (env.VITE_SUPPORT_PHONE as string) || "+91 95997 67528",
  supportHours: "9 am – 8 pm IST, Monday to Sunday",
  /** FSSAI state licence. */
  fssai: (env.VITE_FSSAI as string) || "10826005000272",
  fssaiValidTill: "08-02-2027",
  cin: "U47734HR2025PTC133786",
  registeredOffice: "205, Arcadia Unitech, Sector-49, Gurugram, Haryana 122018",
  operatingPremises: "LGF, G-45, Sushant Shopping Arcade, Sushant Marg, Gurugram, Haryana 122002",
  grievanceOfficer: { name: "Abhiyash", email: "abhiyash@doggzi.com" },
  // App stores (Fresh Food is ordered in the app)
  appStoreUrl: "https://apps.apple.com/in/app/doggzi/id6757533673",
  playStoreUrl: "https://play.google.com/store/apps/details?id=com.doggzi.doggzi&hl=en_IN&referrer=utm_source%3Dweb%26utm_medium%3Dfresh_food",
  /** UA-sniffing redirect (nginx gateway). QR codes point here. */
  appRedirectPath: "/app",
  // Official Apple / Google badge artwork, unmodified (self-hosted copies). Swap for files from Apple/Google directly.
  appStoreBadge: "/brand/badges/app-store-badge.svg",
  playStoreBadge: "/brand/badges/google-play-badge.svg",
  social: {
    instagram: "https://instagram.com/",
    youtube: "https://youtube.com/",
    linkedin: "https://linkedin.com/",
  },
} as const;

export const waLink = (text?: string, number: string = SITE.whatsapp) =>
  `https://wa.me/${number}${text ? `?text=${encodeURIComponent(text)}` : ""}`;
