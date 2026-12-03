// Style A illustration set (apps/web/public/brand/illustrations/style-a/), one 400x300 SVG per
// SKU x pet type. Each is a standalone, pre-rendered scene — no inline animation, just <img>.
export const STYLE_A_SKUS = [
  "bath-blow-dry", "full-haircut", "face-styling", "nail-trim", "ear-cleaning", "dental-cleaning",
  "spa-massage", "de-shedding", "tick-flea", "puppy-training", "obedience-home", "vet-vaccination",
] as const;
export type StyleASku = (typeof STYLE_A_SKUS)[number];

export const illustrationSrc = (sku: StyleASku, petType: "dog" | "cat"): string => `/brand/illustrations/style-a/${sku}-${petType}.svg`;

/** Booking catalog items carry a `scene` key (services/booking's ServiceItem.scene_key) — this maps
 * each one to its closest Style A scene. Several scene keys share a scene (e.g. every bath variant
 * uses the one bath & blow-dry illustration) since Style A doesn't have a scene per price tier. */
export const SKU_FOR_SCENE: Record<string, StyleASku> = {
  bathdry: "bath-blow-dry",
  medbath: "bath-blow-dry",
  bath: "bath-blow-dry",
  dry: "bath-blow-dry",
  pompom: "full-haircut",
  fulltrim: "full-haircut",
  breed: "full-haircut",
  trim: "full-haircut",
  style: "face-styling",
  massage: "spa-massage",
  oil: "spa-massage",
  dental: "dental-cleaning",
  dematLight: "de-shedding",
  dematNormal: "de-shedding",
  training: "puppy-training",
  boarding: "obedience-home",
  pickup: "vet-vaccination",
};

/** Package cards show one representative scene — Style A has no multi-step sequence art. */
export const PACKAGE_HERO_SKU: Record<string, StyleASku> = {
  "full-package": "full-haircut",
  "trimming-package": "full-haircut",
  "shower-package": "bath-blow-dry",
};

export const skuForScene = (scene: string): StyleASku => SKU_FOR_SCENE[scene] || "bath-blow-dry";
