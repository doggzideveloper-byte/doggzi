import { useEffect, useRef } from "react";
import type { StyleASku } from "@/content/illustrations";
import { isLowPower, isReduced } from "@/lib/reducedMotion";

/** Ported from the Claude Design project's ServiceAction.dc.html ("Services Illustrations - Line
 * Art"): a groomer's/vet's hand does the actual service on a 2.8s loop with a held key moment, the
 * pet reacts (blink, ear-wiggle, wag) at the end. `vet-checkup` is ported for completeness but isn't
 * wired to any real booking SKU yet (see content/services.ts CATALOG). */
export type ActionSku = StyleASku | "vet-checkup";

const D = 2800;
const INK = "var(--dz-ink)", OR = "var(--dz-orange)", PK = "var(--dz-pink)", GR = "var(--dz-green)", W = "var(--dz-white)";
const ROOT_STROKE = "var(--art-stroke)";
const VB = 'style="transform-box:view-box;transform-origin:0px 0px"';
const FB = 'style="transform-box:fill-box;transform-origin:center"';
const tr = (x: number, y: number) => `translate(${x}px, ${y}px)`;
const rot = (d: number) => `rotate(${d}deg)`;

type PetOpts = { innerEar?: string; mouthOpen?: boolean; noRightPaw?: boolean; lie?: boolean };

// ---------- pets ----------
function headFront(t: "dog" | "cat", o: PetOpts): string {
  const cat = t === "cat";
  const earCat = `<path d="M-10 6 L-6 -22 L10 -8 Z"/><path d="M-6 0 L-4 -14 L4 -7 Z" fill="${o.innerEar || W}" stroke-width="1.6"/>`;
  const earDog = `<path d="M0 0 C-12 -2 -18 14 -14 30 C-12 36 -4 34 -2 28 C0 18 4 8 0 0 Z"/>`;
  const ears = (inner: string) => `<g transform="translate(${cat ? -14 : -22} -40)"><g data-a="earL" ${VB}>${inner}</g></g><g transform="translate(${cat ? 14 : 22} -40) scale(-1 1)"><g data-a="earR" ${VB}>${inner}</g></g>`;
  const mouth = o.mouthOpen
    ? `<path d="M-13 -9 C-11 6 11 6 13 -9 Z" fill="${PK}"/>${[-10, -5.2, -0.4, 4.4].map((x) => `<rect x="${x + 0.2}" y="-9" width="4.4" height="4.6" rx="1.2" fill="${W}" stroke-width="1.3"/>`).join("")}`
    : `<path d="M0 -12.4 V-9 M-6 -8 c3 3 6 2 6 -1 c0 3 3 4 6 1" fill="none" stroke-width="2"/>`;
  const eyes = `<g data-a="eyes" ${FB}><circle cx="-10" cy="-27" r="3.2" fill="${INK}" stroke="none"/><circle cx="10" cy="-27" r="3.2" fill="${INK}" stroke="none"/></g><g data-a="shut" opacity="0"><path d="M-14 -27 c3 3 6 3 8 0 M6 -27 c3 3 6 3 8 0" fill="none" stroke-width="2"/></g>`;
  if (cat) return `${ears(earCat)}<ellipse cx="0" cy="-22" rx="27" ry="23"/>${eyes}<path d="M-3.5 -16 H3.5 L0 -12 Z" fill="${INK}" stroke="none"/>${mouth}<path d="M-11 -12 H-28 M-11 -9 L-27 -4 M11 -12 H28 M11 -9 L27 -4" fill="none" stroke-width="1.5"/>`;
  return `<ellipse cx="0" cy="-24" rx="27" ry="25"/>${ears(earDog)}${eyes}<ellipse cx="0" cy="-11" rx="13" ry="10"/><ellipse cx="0" cy="-16" rx="5" ry="3.6" fill="${INK}" stroke="none"/>${mouth}`;
}
function petFront(t: "dog" | "cat", o: PetOpts = {}): string {
  const cat = t === "cat";
  const tp = cat ? "M0 0 C-20 0 -30 -18 -24 -36 C-20 -46 -10 -44 -12 -36" : "M0 0 C-14 -2 -24 -12 -24 -30";
  const tail = `<g transform="translate(-28 -8)"><g data-a="tail" ${VB}><path d="${tp}" fill="none" stroke-width="8"/><path d="${tp}" fill="none" stroke="${W}" stroke-width="3.6"/></g></g>`;
  const rp = o.noRightPaw ? "" : `<path d="M5 0 C5 -11 24 -11 24 0 Z"/><path d="M11 0 v-4 M17 0 v-4" fill="none" stroke-width="1.6"/>`;
  return `${tail}<path d="M-32 0 C-36 -28 -24 -58 0 -62 C24 -58 36 -28 32 0 Z"/><path d="M-7 -44 C-3 -38 3 -38 7 -44" fill="none" stroke-width="1.8"/><path d="M-24 0 C-24 -11 -5 -11 -5 0 Z"/><path d="M-17 0 v-4 M-11 0 v-4" fill="none" stroke-width="1.6"/>${rp}<g transform="translate(0 -56)"><g data-a="head" ${VB}>${headFront(t, o)}</g></g>`;
}
function petSide(t: "dog" | "cat", o: PetOpts = {}): string {
  const cat = t === "cat", dy = o.lie ? 12 : 0;
  const tp = cat ? "M0 0 C-16 -2 -26 -20 -18 -36 C-14 -42 -6 -38 -9 -33" : "M0 0 C-10 -4 -16 -16 -12 -28";
  const tail = `<g transform="translate(-44 ${-38 + dy})"><g data-a="tail" ${VB}><path d="${tp}" fill="none" stroke-width="8"/><path d="${tp}" fill="none" stroke="${W}" stroke-width="3.6"/></g></g>`;
  const legs = o.lie ? "" : `<path d="M-38 -16 V-1 C-38 1 -30 1 -30 -1 V-16 Z M-24 -16 V-1 C-24 1 -16 1 -16 -1 V-16 Z M18 -16 V-1 C18 1 26 1 26 -1 V-16 Z M32 -16 V-1 C32 1 40 1 40 -1 V-16 Z"/>`;
  const body = `<g transform="translate(0 ${dy})"><path d="M-46 -28 C-46 -48 -22 -54 8 -52 C30 -51 44 -46 44 -32 C44 -18 36 -14 26 -14 L-34 -14 C-42 -14 -46 -20 -46 -28 Z"/></g>`;
  const paws = o.lie ? `<ellipse cx="46" cy="-4" rx="11" ry="5"/><ellipse cx="32" cy="-3.5" rx="9" ry="4.5"/>` : "";
  const eyes = `<g data-a="eyes" ${FB}><circle cx="16" cy="-19" r="2.8" fill="${INK}" stroke="none"/></g><g data-a="shut" opacity="0"><path d="M12 -19 c2 2.6 5 2.6 7 0" fill="none" stroke-width="2"/></g>`;
  const head = cat
    ? `<path d="M-2 -24 L1 -44 L14 -31 Z M12 -30 L22 -44 L27 -24 Z"/><ellipse cx="10" cy="-14" rx="19" ry="16"/>${eyes}<path d="M27 -15 L33 -14 L29 -10 Z" fill="${INK}" stroke="none"/><path d="M28 -8 c1 2 3 2 4 1 M26 -10 H42 M26 -7 L41 -2" fill="none" stroke-width="1.5"/>`
    : `<ellipse cx="10" cy="-14" rx="20" ry="18"/><path d="M20 -19 C34 -21 43 -15 41 -7 C39 -1 27 -1 20 -3 Z"/><ellipse cx="40" cy="-13" rx="3.6" ry="3" fill="${INK}" stroke="none"/><path d="M28 -5 c4 2 8 1 11 -2" fill="none" stroke-width="2"/>${eyes}<g transform="translate(2 -26)"><g data-a="earL" ${VB}><path d="M0 0 C-10 2 -12 20 -6 28 C-2 30 4 20 4 8 Z"/></g></g>`;
  return `${tail}${legs}${body}${paws}<g transform="translate(34 ${-46 + dy + (o.lie ? 4 : 0)})"><g data-a="head" ${VB}>${head}</g></g>`;
}
const F = (x: number, y: number, s: number, inner: string) => `<g data-scaled="" transform="translate(${x} ${y}) scale(${s})"><g data-a="pet" ${VB}>${inner}</g></g>`;

// ---------- props ----------
const handShape = (sl: string) => `<rect x="1" y="-12" width="80" height="24" rx="5" fill="${sl}"/><path d="M8 -12 V12" fill="none" stroke-width="2"/><path d="M2 -11 C-8 -13 -20 -12 -30 -8 C-37 -5 -37 2 -31 3 L-16 3 C-21 6 -22 11 -17 12 C-10 13 -3 10 2 10 Z" fill="${W}"/><path d="M-30 -2.5 H-17" fill="none" stroke-width="1.6"/>`;
const H = (x: number, y: number, r: number | string, sl: string, under = "", name = "hand", over = "") => `<g transform="translate(${x} ${y})"><g data-a="${name}" ${VB}><g transform="rotate(${r})">${under}${handShape(sl)}${over}</g></g></g>`;
const scissors = (x: number, y: number, c: string) => `<g transform="translate(${x} ${y})"><g data-a="bladeA" ${VB}><path d="M0 0 L-30 -6.5 C-33 -2.5 -30 0 -27 0.8 Z" fill="${W}"/><path d="M0 0 L12 -6" fill="none" stroke-width="2.4"/><circle cx="16" cy="-8" r="5" fill="${c}"/></g><g data-a="bladeB" ${VB}><path d="M0 0 L-30 6.5 C-33 2.5 -30 0 -27 -0.8 Z" fill="${W}"/><path d="M0 0 L12 6" fill="none" stroke-width="2.4"/><circle cx="16" cy="8" r="5" fill="${c}"/></g><circle r="1.8" fill="${INK}" stroke="none"/></g>`;
const tuft = (x: number, y: number, n: number) => `<g transform="translate(${x} ${y})"><g data-a="tuft${n}" ${FB}><path d="M-5 0 c2 -6 4 -6 5 0 c1 -7 5 -7 5 0" fill="none" stroke-width="2"/></g></g>`;
const dropAt = (x: number, y: number, name: string) => `<g transform="translate(${x} ${y})"><g data-a="${name}" ${FB}><path d="M0 -6 C0 -6 -4 -1 -4 1.5 a4 4 0 0 0 8 0 C4 -1 0 -6 0 -6 Z" fill="${W}" stroke-width="1.8"/></g></g>`;
const bub = (x: number, y: number, r: number, name: string) => `<g transform="translate(${x} ${y})"><g data-a="${name}" ${FB}><circle r="${r}" fill="${W}" stroke-width="1.8"/><path d="M${-r * 0.45} ${-r * 0.2} a${r * 0.5} ${r * 0.5} 0 0 1 ${r * 0.4} ${-r * 0.35}" fill="none" stroke-width="1.3"/></g></g>`;
const stream = (d: string, name = "stream") => `<g data-a="${name}" opacity="0"><path d="${d}" fill="none" stroke-width="6.4"/><path d="${d}" fill="none" stroke="${W}" stroke-width="3"/></g>`;
const ground = () => `<path d="M12 162 H228" fill="none" stroke-width="2"/>`;
const mug = `<rect x="-54" y="-16" width="22" height="24" rx="3" fill="${OR}"/><path d="M-32 -10 c6 0 6 10 0 10" fill="none" stroke-width="2.4"/>`;

// ---------- animation helpers ----------
type Pair = [number, Record<string, string | number>];
function play(root: SVGElement | HTMLElement, name: string, pairs: Pair[], opts: KeyframeAnimationOptions = {}): Animation[] {
  const els = [...root.querySelectorAll<SVGElement>(`[data-a="${name}"]`)];
  let prevFrame: Record<string, string | number> = {};
  const kf: (Keyframe & { offset: number })[] = pairs.map(([o, p]) => {
    prevFrame = { ...prevFrame, ...p };
    return { ...prevFrame, offset: o, easing: "ease-in-out" };
  });
  if (kf[kf.length - 1].offset < 1) kf.push({ ...prevFrame, offset: 1 });
  return els.map((el) => el.animate(kf, { duration: D, iterations: Infinity, fill: "both", ...opts }));
}
const wag = (r: SVGElement, at: number) => play(r, "tail", [[0, { transform: rot(0) }], [at, { transform: rot(0) }], [at + 0.035, { transform: rot(-18) }], [at + 0.07, { transform: rot(14) }], [at + 0.105, { transform: rot(-10) }], [Math.min(1, at + 0.14), { transform: rot(0) }]]);
const blink = (r: SVGElement, times: number[]) => play(r, "eyes", [[0, { transform: "scaleY(1)" }], ...times.flatMap((t) => [[t, { transform: "scaleY(1)" }], [t + 0.025, { transform: "scaleY(0.1)" }], [t + 0.05, { transform: "scaleY(1)" }]] as Pair[])]);
const shut = (r: SVGElement, a: number, b: number) => [
  ...play(r, "eyes", [[0, { opacity: 1 }], [a - 0.03, { opacity: 1 }], [a, { opacity: 0 }], [b, { opacity: 0 }], [b + 0.03, { opacity: 1 }]]),
  ...play(r, "shut", [[0, { opacity: 0 }], [a - 0.03, { opacity: 0 }], [a, { opacity: 1 }], [b, { opacity: 1 }], [b + 0.03, { opacity: 0 }]]),
];
const earWiggle = (r: SVGElement, at: number) => ["earL", "earR"].flatMap((n) => play(r, n, [[0, { transform: rot(0) }], [at, { transform: rot(0) }], [at + 0.03, { transform: rot(-12) }], [at + 0.06, { transform: rot(8) }], [Math.min(1, at + 0.09), { transform: rot(0) }]]));
const snipBlades = (r: SVGElement, closes: number[]) => {
  const fr = (s: number): Pair[] => [[0, { transform: rot(s) }], ...closes.flatMap((c): Pair[] => [[c - 0.04, { transform: rot(s) }], [c, { transform: rot(0) }], [c + 0.07, { transform: rot(0) }], [c + 0.11, { transform: rot(s) }]])];
  return [...play(r, "bladeA", fr(-14)), ...play(r, "bladeB", fr(14))];
};
const fall = (r: SVGElement, name: string, s: number, dy: number, spin?: number) => play(r, name, [[0, { transform: tr(0, 0) + " " + rot(0), opacity: 0 }], [s, { transform: tr(0, 0) + " " + rot(0), opacity: 0 }], [s + 0.02, { opacity: 1 }], [Math.min(0.99, s + 0.2), { transform: tr(spin ? 3 : 0, dy) + " " + rot(spin || 0), opacity: 0 }]]);
const popIn = (r: SVGElement, name: string, a: number, b: number, o: KeyframeAnimationOptions = {}) => play(r, name, [[0, { transform: "scale(0)", opacity: 0 }], [a, { transform: "scale(0)", opacity: 0 }], [a + 0.06, { transform: "scale(1.12)", opacity: 1 }], [a + 0.09, { transform: "scale(1)", opacity: 1 }], [b, { transform: "scale(1)", opacity: 1 }], [b + 0.05, { transform: "scale(0)", opacity: 0 }]], o);

interface Scene {
  label: string;
  keyT: number;
  svg: (t: "dog" | "cat") => string;
  anim: (r: SVGElement, t: "dog" | "cat") => Animation[];
}

const SCENES: Record<ActionSku, Scene> = {
  "bath-blow-dry": {
    label: "bath: a hand pours water from a mug, then lathers foam",
    keyT: 0.3,
    svg: (t) => ground() + F(105, 160, 1, petFront(t))
      + ["foam", "foam", "foam", "foam"].map((n, k) => bub([92, 104, 117, 98][k], [62, 57, 62, 67][k], [6, 7, 6, 4.5][k], n)).join("")
      + `<path d="M46 124 H164 V144 C164 156 156 162 144 162 H66 C54 162 46 156 46 144 Z" fill="${GR}"/><path d="M40 124 H170" fill="none" stroke-width="4"/><path d="M62 162 l-4 8 M148 162 l4 8" fill="none" stroke-width="2.4"/>`
      + [[70, 121, 5], [83, 118, 6], [128, 118, 6], [143, 121, 5]].map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${W}" stroke-width="1.8"/>`).join("")
      + stream("M126 47 C121 52 116 55 111 59") + dropAt(98, 46, "drop") + dropAt(114, 44, "drop")
      + H(178, 34, 0, GR, mug) + H(136, 20, -70, GR, "", "hand2"),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(0, 0) + " " + rot(0), opacity: 1 }], [0.1, { transform: tr(0, 0) + " " + rot(-28) }], [0.36, { transform: tr(0, 0) + " " + rot(-28), opacity: 1 }], [0.44, { transform: tr(40, -24) + " " + rot(0), opacity: 0 }], [0.92, { transform: tr(40, -24) + " " + rot(0), opacity: 0 }], [1, { transform: tr(0, 0) + " " + rot(0), opacity: 1 }]]),
      ...play(r, "stream", [[0, { opacity: 0 }], [0.12, { opacity: 0 }], [0.16, { opacity: 1 }], [0.36, { opacity: 1 }], [0.4, { opacity: 0 }]]),
      ...play(r, "drop", [[0, { transform: tr(0, 0), opacity: 0 }], [0.16, { transform: tr(0, 0), opacity: 0 }], [0.2, { opacity: 1 }], [0.34, { transform: tr(0, 9), opacity: 0 }]]),
      ...play(r, "hand2", [[0, { transform: tr(30, -30), opacity: 0 }], [0.44, { transform: tr(30, -30), opacity: 0 }], [0.5, { transform: tr(0, 0), opacity: 1 }], [0.56, { transform: tr(-8, 4) }], [0.62, { transform: tr(-4, 10) }], [0.68, { transform: tr(4, 6) }], [0.74, { transform: tr(-8, 4) }], [0.8, { transform: tr(-4, 10) }], [0.86, { transform: tr(0, 0), opacity: 1 }], [0.92, { transform: tr(30, -30), opacity: 0 }]]),
      ...popIn(r, "foam", 0.54, 0.9),
      ...play(r, "head", [[0, { transform: rot(0) }], [0.5, { transform: rot(0) }], [0.58, { transform: rot(6) }], [0.84, { transform: rot(6) }], [0.9, { transform: rot(0) }]]),
      ...blink(r, [0.24]), ...earWiggle(r, 0.9),
    ],
  },
  "full-haircut": {
    label: "full haircut: scissors snip along the back and hair tufts fall",
    keyT: 0.22,
    svg: (t) => ground() + F(110, 160, 1.05, petSide(t)) + tuft(74, 107, 0) + tuft(100, 105, 1) + tuft(126, 104, 2) + H(25.4, 75.3, "-145) scale(1 -1", GR, "", "hand", scissors(-28, -2, OR)),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(0, 0) }], [0.27, { transform: tr(0, 0) }], [0.33, { transform: tr(26, 0) }], [0.57, { transform: tr(26, 0) }], [0.63, { transform: tr(52, 0) }], [0.85, { transform: tr(52, 0) }], [0.96, { transform: tr(0, 0) }]]),
      ...snipBlades(r, [0.18, 0.48, 0.76]),
      ...fall(r, "tuft0", 0.2, 52, 80), ...fall(r, "tuft1", 0.5, 52, -70), ...fall(r, "tuft2", 0.78, 50, 80),
      ...blink(r, [0.52]), ...wag(r, 0.86),
    ],
  },
  "face-styling": {
    label: "face styling: small scissors trim the fur around the face",
    keyT: 0.22,
    svg: (t) => F(110, 252, 2, petFront(t)) + tuft(156, 104, 0) + tuft(150, 90, 1) + H(214, 90, -12, GR, scissors(-28, -2, PK)),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(0, 0) }], [0.4, { transform: tr(0, 0) }], [0.47, { transform: tr(-4, -14) }], [0.8, { transform: tr(-4, -14) }], [0.9, { transform: tr(0, 0) }]]),
      ...snipBlades(r, [0.18, 0.6]),
      ...fall(r, "tuft0", 0.2, 40, 70), ...fall(r, "tuft1", 0.62, 44, -60),
      ...play(r, "head", [[0, { transform: rot(0) }], [0.1, { transform: rot(5) }], [0.84, { transform: rot(5) }], [0.92, { transform: rot(0) }]]),
      ...blink(r, [0.2, 0.62]), ...earWiggle(r, 0.9),
    ],
  },
  "nail-trim": {
    label: "nail trim: a hand holds the paw and a clipper clips a nail",
    keyT: 0.45,
    svg: (t) => ground() + F(80, 160, 1, petFront(t, { noRightPaw: true }))
      + `<g transform="translate(98 120)"><g data-a="paw" ${VB}><path d="M0 -8 C14 -10 26 -6 34 -2 L34 12 C24 10 12 10 0 12 Z"/><ellipse cx="42" cy="5" rx="12" ry="10"/><path d="M46 -1 l3 -1.5 M47 5 h3.5 M46 11 l3 1.5" fill="none" stroke-width="1.6"/><path d="M53 -2 l8 1.4 l-8 2.6 Z M53 4 l4 1 l-4 2 Z M53 10 l8 1.4 l-8 2.6 Z" fill="${W}" stroke-width="1.4"/><g transform="translate(59 5)"><g data-a="nailbit" ${FB}><path d="M-2 -1.2 l5 1.2 l-5 1.6 Z" fill="${OR}" stroke-width="1.2"/></g></g></g></g>`
      + H(170, 160, 40, GR, "", "hold")
      + H(208, 117, -8, GR, `<g transform="translate(-36 0)"><path d="M0 0 L-14 2.5 L-13 0 Z" fill="${W}"/><path d="M0 0 L26 9" fill="none" stroke-width="7"/><path d="M0 0 L26 9" fill="none" stroke="${OR}" stroke-width="3.4"/><g data-a="clipA" ${VB}><path d="M0 0 L-14 -2.5 L-13 0 Z" fill="${W}"/><path d="M0 0 L26 -9" fill="none" stroke-width="7"/><path d="M0 0 L26 -9" fill="none" stroke="${OR}" stroke-width="3.4"/></g><circle r="2" fill="${INK}" stroke="none"/></g>`),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(26, -12), opacity: 0 }], [0.08, { transform: tr(20, -8), opacity: 1 }], [0.28, { transform: tr(0, 0) }], [0.56, { transform: tr(0, 0) }], [0.7, { transform: tr(26, -12), opacity: 1 }], [0.78, { opacity: 0 }]]),
      ...play(r, "clipA", [[0, { transform: rot(-18) }], [0.3, { transform: rot(-18) }], [0.36, { transform: rot(0) }], [0.52, { transform: rot(0) }], [0.58, { transform: rot(-18) }]]),
      ...play(r, "nailbit", [[0, { transform: tr(0, 0) + " " + rot(0), opacity: 1 }], [0.38, { transform: tr(0, 0) + " " + rot(0), opacity: 1 }], [0.7, { transform: tr(5, 34) + " " + rot(160), opacity: 0 }], [0.96, { transform: tr(5, 34) + " " + rot(160), opacity: 0 }], [0.97, { transform: tr(0, 0) + " " + rot(0), opacity: 0 }], [1, { opacity: 1 }]]),
      ...play(r, "paw", [[0, { transform: rot(0) }], [0.74, { transform: rot(0) }], [0.78, { transform: rot(-6) }], [0.82, { transform: rot(4) }], [0.86, { transform: rot(0) }]]),
      ...blink(r, [0.37]), ...wag(r, 0.86),
    ],
  },
  "ear-cleaning": {
    label: "ear cleaning: a cotton swab wipes outward from inside the ear",
    keyT: 0.42,
    svg: (t) => {
      const cat = t === "cat", tx = cat ? 138 : 146, ty = cat ? 54 : 68;
      return F(110, 236, 1.8, petFront(t, { innerEar: PK })) + H(tx + 68.9, ty + 12.2, 10, GR, `<path d="M-30 0 H-64" fill="none" stroke-width="2.6"/><ellipse cx="-70" cy="0" rx="7" ry="5" fill="${W}"/>`);
    },
    anim: (r, t) => {
      const w = t === "cat" ? tr(5, -14) : tr(16, -8);
      const lift = t === "cat" ? [] : play(r, "earR", [[0, { transform: rot(0) }], [0.08, { transform: rot(0) }], [0.16, { transform: rot(55) }], [0.84, { transform: rot(55) }], [0.92, { transform: rot(0) }]]);
      return [
        ...lift,
        ...play(r, "hand", [[0, { transform: tr(30, -6), opacity: 0 }], [0.08, { transform: tr(20, -4), opacity: 1 }], [0.2, { transform: tr(0, 0) }], [0.28, { transform: tr(0, 0) }], [0.42, { transform: w }], [0.48, { transform: tr(0, 0) }], [0.56, { transform: tr(0, 0) }], [0.7, { transform: w }], [0.78, { transform: tr(30, -6), opacity: 1 }], [0.86, { opacity: 0 }]]),
        ...play(r, "head", [[0, { transform: rot(0) }], [0.2, { transform: rot(5) }], [0.8, { transform: rot(5) }], [0.88, { transform: rot(0) }]]),
        ...shut(r, 0.3, 0.76),
        ...play(r, "earL", [[0, { transform: rot(0) }], [0.9, { transform: rot(0) }], [0.93, { transform: rot(-12) }], [0.96, { transform: rot(8) }], [1, { transform: rot(0) }]]),
      ];
    },
  },
  "dental-cleaning": {
    label: "teeth cleaning: a toothbrush brushes along the teeth",
    keyT: 0.2,
    svg: (t) => F(110, 250, 2, petFront(t, { mouthOpen: true })) + bub(100, 130, 2.6, "foam") + bub(114, 131, 2.2, "foam") + bub(124, 128, 2.4, "foam")
      + H(226, 124, 0, GR, `<path d="M-28 0 H-76" fill="none" stroke-width="7"/><path d="M-28 0 H-76" fill="none" stroke="${GR}" stroke-width="3.6"/><rect x="-92" y="-6" width="18" height="8" rx="2" fill="${W}"/><path d="M-90 -6 V-11 M-86 -6 V-11 M-82 -6 V-11 M-78 -6 V-11" fill="none" stroke-width="1.6"/>`),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(28, 4), opacity: 0 }], [0.06, { transform: tr(0, 0), opacity: 1 }], [0.2, { transform: tr(-38, 0) }], [0.34, { transform: tr(0, 0) }], [0.48, { transform: tr(-38, 0) }], [0.62, { transform: tr(0, 0) }], [0.76, { transform: tr(-38, 0) }], [0.88, { transform: tr(0, 0), opacity: 1 }], [0.94, { transform: tr(28, 4), opacity: 0 }]]),
      ...popIn(r, "foam", 0.18, 0.9),
      ...blink(r, [0.5]), ...earWiggle(r, 0.9),
    ],
  },
  "spa-massage": {
    label: "massage: two hands press and knead the back while the pet closes its eyes",
    keyT: 0.48,
    svg: (t) => `<rect x="40" y="152" width="150" height="14" rx="7" fill="${GR}"/>` + F(110, 160, 1.1, petSide(t, { lie: true })) + H(92, 80, -90, PK, "", "handL") + H(128, 78, -90, PK, "", "handR"),
    anim: (r) => [
      ...play(r, "handL", [[0, { transform: tr(0, -6) }], [0.12, { transform: tr(0, 4) }], [0.24, { transform: tr(0, 4) }], [0.34, { transform: tr(0, -6) }], [0.62, { transform: tr(0, -6) }], [0.72, { transform: tr(0, 4) }], [0.84, { transform: tr(0, 4) }], [0.94, { transform: tr(0, -6) }]]),
      ...play(r, "handR", [[0, { transform: tr(0, -6) }], [0.32, { transform: tr(0, -6) }], [0.42, { transform: tr(0, 4) }], [0.54, { transform: tr(0, 4) }], [0.64, { transform: tr(0, -6) }]]),
      ...play(r, "pet", [[0, { transform: "scale(1, 1)" }], [0.12, { transform: "scale(1, 0.985)" }], [0.24, { transform: "scale(1, 0.985)" }], [0.33, { transform: "scale(1, 1)" }], [0.42, { transform: "scale(1, 0.985)" }], [0.54, { transform: "scale(1, 0.985)" }], [0.63, { transform: "scale(1, 1)" }], [0.72, { transform: "scale(1, 0.985)" }], [0.84, { transform: "scale(1, 0.985)" }], [0.93, { transform: "scale(1, 1)" }]]),
      ...shut(r, 0.2, 0.92), ...wag(r, 0.84),
    ],
  },
  "de-shedding": {
    label: "de-shedding: a brush strokes one way along the back and loose fur lifts off",
    keyT: 0.2,
    svg: (t) => ground() + F(110, 160, 1.05, petSide(t)) + tuft(112, 102, 0) + tuft(92, 102, 1) + tuft(108, 100, 2) + tuft(84, 102, 3)
      + H(120, 46, -90, GR, `<path d="M-34 0 H-42" fill="none" stroke-width="6"/><rect x="-52" y="-17" width="12" height="34" rx="3" fill="${OR}"/><path d="M-52 -14 h-6 M-52 -8 h-6 M-52 -2 h-6 M-52 4 h-6 M-52 10 h-6 M-52 16 h-6" fill="none" stroke-width="1.6"/>`),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(0, -12) }], [0.06, { transform: tr(0, 0) }], [0.34, { transform: tr(-50, 0) }], [0.42, { transform: tr(-50, -12) }], [0.5, { transform: tr(0, -12) }], [0.56, { transform: tr(0, 0) }], [0.84, { transform: tr(-50, 0) }], [0.92, { transform: tr(-50, -12) }], [1, { transform: tr(0, -12) }]]),
      ...[0.14, 0.26, 0.64, 0.76].flatMap((s, k) => play(r, `tuft${k}`, [[0, { transform: tr(0, 0) + " " + rot(0), opacity: 0 }], [s, { transform: tr(0, 0) + " " + rot(0), opacity: 0 }], [s + 0.03, { opacity: 1 }], [s + 0.22, { transform: tr(-10, -28) + " " + rot(-40), opacity: 0 }]])),
      ...play(r, "head", [[0, { transform: rot(0) }], [0.1, { transform: rot(-5) }], [0.84, { transform: rot(-5) }], [0.92, { transform: rot(0) }]]),
      ...blink(r, [0.45]), ...wag(r, 0.86),
    ],
  },
  "tick-flea": {
    label: "tick & flea treatment: drops on the neck, foam, then a rinse",
    keyT: 0.17,
    svg: (t) => ground() + F(110, 160, 1.05, petSide(t))
      + ["foam", "foam", "foam", "foam"].map((n, k) => bub([128, 112, 96, 80][k], [100, 98, 100, 104][k], [5.5, 6.5, 6, 5][k], n)).join("")
      + dropAt(122, 95, "ddrop") + stream("M124 56 C118 68 114 80 112 94") + dropAt(100, 108, "rdrop") + dropAt(126, 108, "rdrop")
      + H(122, 31, -90, GR, `<g transform="translate(-44 0)"><g data-a="bottle" ${FB}><rect x="-9" y="-11" width="18" height="22" rx="4" fill="${GR}"/><path d="M0 -5 V5 M-5 0 H5" fill="none" stroke="${W}" stroke-width="2.6"/></g></g><path d="M-53 -3 L-61 0 L-53 3 Z" fill="${W}"/>`)
      + H(176, 44, 0, GR, mug, "hand2"),
    anim: (r) => [
      ...play(r, "bottle", [[0, { transform: "scale(1)" }], [0.12, { transform: "scale(1)" }], [0.15, { transform: "scale(0.88)" }], [0.19, { transform: "scale(1)" }], [0.25, { transform: "scale(0.88)" }], [0.29, { transform: "scale(1)" }]]),
      ...play(r, "ddrop", [[0, { transform: tr(0, 0), opacity: 0 }], [0.13, { transform: tr(0, 0), opacity: 0 }], [0.15, { opacity: 1 }], [0.23, { transform: tr(0, 8), opacity: 0 }], [0.24, { transform: tr(0, 0), opacity: 0 }], [0.26, { opacity: 1 }], [0.33, { transform: tr(0, 8), opacity: 0 }]]),
      ...play(r, "hand", [[0, { transform: tr(0, 0), opacity: 1 }], [0.34, { transform: tr(0, 0), opacity: 1 }], [0.42, { transform: tr(0, -50), opacity: 0 }], [0.95, { transform: tr(0, -50), opacity: 0 }], [1, { transform: tr(0, 0), opacity: 1 }]]),
      ...play(r, "foam", [[0, { transform: "scale(0)", opacity: 0 }], [0.38, { transform: "scale(0)", opacity: 0 }], [0.46, { transform: "scale(1)", opacity: 1 }], [0.74, { transform: "scale(1)", opacity: 1 }], [0.86, { transform: "scale(0.5)", opacity: 0 }]]),
      ...play(r, "hand2", [[0, { transform: tr(40, -30) + " " + rot(0), opacity: 0 }], [0.56, { transform: tr(40, -30) + " " + rot(0), opacity: 0 }], [0.62, { transform: tr(0, 0) + " " + rot(0), opacity: 1 }], [0.68, { transform: tr(0, 0) + " " + rot(-28) }], [0.86, { transform: tr(0, 0) + " " + rot(-28), opacity: 1 }], [0.92, { transform: tr(40, -30) + " " + rot(0), opacity: 0 }]]),
      ...play(r, "stream", [[0, { opacity: 0 }], [0.68, { opacity: 0 }], [0.71, { opacity: 1 }], [0.86, { opacity: 1 }], [0.89, { opacity: 0 }]]),
      ...play(r, "rdrop", [[0, { transform: tr(0, 0), opacity: 0 }], [0.72, { transform: tr(0, 0), opacity: 0 }], [0.75, { opacity: 1 }], [0.9, { transform: tr(0, 40), opacity: 0 }]]),
      ...play(r, "pet", [[0, { transform: rot(0) }], [0.9, { transform: rot(0) }], [0.92, { transform: rot(-2) }], [0.94, { transform: rot(2) }], [0.96, { transform: rot(-1.5) }], [0.98, { transform: rot(0) }]]),
      ...blink(r, [0.17]), ...wag(r, 0.86),
    ],
  },
  "puppy-training": {
    label: "training in the park: a hand holds up a treat, the pet sits and gets the treat",
    keyT: 0.42,
    svg: (t) => ground() + `<path d="M34 162 V104" fill="none" stroke-width="5"/><circle cx="34" cy="86" r="26" fill="${GR}"/><path d="M22 84 c4 -6 10 -6 14 0 M36 96 c4 -5 9 -5 12 0" fill="none" stroke-width="1.8"/><path d="M60 162 l3 -7 l3 7 M84 162 l2 -6 l3 6 M170 162 l3 -7 l3 7 M196 162 l3 -6 l3 6" fill="none" stroke-width="1.8"/>`
      + F(120, 160, 1, petFront(t))
      + H(196, 40, -20, GR, `<g transform="translate(-40 -6)"><g data-a="treat" ${FB}><path d="M-7 -2.5 H7 C8 -7 13 -6 12.5 -2.5 C15 -1 15 2 12.5 3 C13 6.5 8 7.5 7 3 H-7 C-8 7.5 -13 6.5 -12.5 3 C-15 2 -15 -1 -12.5 -2.5 C-13 -6 -8 -7 -7 -2.5 Z" fill="${OR}"/></g></g>`),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(10, -4) }], [0.12, { transform: tr(0, -8) }], [0.48, { transform: tr(0, -8) }], [0.62, { transform: tr(-34, 54) }], [0.72, { transform: tr(-34, 54) }], [0.84, { transform: tr(10, -4) }]]),
      ...play(r, "treat", [[0, { opacity: 1 }], [0.72, { opacity: 1 }], [0.74, { opacity: 0 }], [0.96, { opacity: 0 }], [1, { opacity: 1 }]]),
      ...play(r, "pet", [[0, { transform: "scale(1, 1)" }], [0.14, { transform: "scale(1, 1)" }], [0.3, { transform: "scale(1.02, 0.86)" }], [0.76, { transform: "scale(1.02, 0.86)" }], [0.88, { transform: "scale(1, 1)" }]]),
      ...play(r, "head", [[0, { transform: rot(0) }], [0.1, { transform: rot(8) }], [0.56, { transform: rot(8) }], [0.64, { transform: rot(0) }]]),
      ...shut(r, 0.75, 0.86), ...wag(r, 0.8),
    ],
  },
  "obedience-home": {
    label: "obedience at home: an open palm signals stay, then the pet gives a high-five",
    keyT: 0.55,
    svg: (t) => `<rect x="20" y="36" width="58" height="58" rx="4" fill="${W}"/><path d="M49 36 V94 M20 65 H78" fill="none" stroke-width="2"/><ellipse cx="116" cy="164" rx="70" ry="8" fill="${PK}"/>`
      + F(116, 160, 1, petFront(t, { noRightPaw: true }))
      + `<g transform="translate(130 118)"><g data-a="paw" ${VB}><path d="M-2 -7 C8 -8 18 -4 22 0 L22 12 C14 10 6 9 -2 9 Z"/><ellipse cx="28" cy="6" rx="10" ry="8.5"/><path d="M33 1 l2.5 -1 M34 6 h3 M33 11 l2.5 1" fill="none" stroke-width="1.5"/></g></g>`
      + H(170, 166, 90, GR),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(0, 8) }], [0.1, { transform: tr(0, 0) }], [0.18, { transform: tr(-4, 0) }], [0.26, { transform: tr(0, 0) }], [0.4, { transform: tr(0, -6) }], [0.66, { transform: tr(0, -6) }], [0.8, { transform: tr(0, 0) }], [1, { transform: tr(0, 8) }]]),
      ...play(r, "paw", [[0, { transform: rot(62) }], [0.36, { transform: rot(62) }], [0.48, { transform: rot(4) }], [0.62, { transform: rot(4) }], [0.74, { transform: rot(62) }]]),
      ...play(r, "head", [[0, { transform: rot(0) }], [0.3, { transform: rot(6) }], [0.7, { transform: rot(6) }], [0.78, { transform: rot(0) }]]),
      ...blink(r, [0.2]), ...shut(r, 0.66, 0.76), ...wag(r, 0.8),
    ],
  },
  "vet-vaccination": {
    label: "vaccination at home: a syringe to the shoulder, then a plaster",
    keyT: 0.45,
    svg: (t) => ground() + F(100, 160, 1, petFront(t))
      + `<g transform="translate(122 112) rotate(-24)"><g data-a="plaster" ${FB}><rect x="-11" y="-5" width="22" height="10" rx="5" fill="${PK}"/><rect x="-4" y="-3.4" width="8" height="6.8" rx="1.5" fill="${W}" stroke-width="1.4"/></g></g>`
      + H(196, 139, 18, W, "", "hand", `<rect x="-60" y="-5" width="30" height="10" rx="2" fill="${W}"/><path d="M-54 -5 v4 M-48 -5 v4 M-42 -5 v4" fill="none" stroke-width="1.3"/><path d="M-60 0 H-74" fill="none" stroke-width="1.6"/><path d="M-62 -6 V6" fill="none" stroke-width="2"/><g data-a="plunger" ${VB}><path d="M-30 0 H-20" fill="none" stroke-width="2.4"/><rect x="-21" y="-7" width="4" height="14" rx="1.5" fill="${OR}"/></g>`),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(26, -6), opacity: 0 }], [0.06, { transform: tr(22, -6), opacity: 1 }], [0.3, { transform: tr(0, 0) }], [0.56, { transform: tr(0, 0) }], [0.68, { transform: tr(26, -6), opacity: 1 }], [0.74, { opacity: 0 }]]),
      ...play(r, "plunger", [[0, { transform: tr(0, 0) }], [0.34, { transform: tr(0, 0) }], [0.46, { transform: tr(-6, 0) }], [0.68, { transform: tr(-6, 0) }], [0.74, { transform: tr(0, 0) }]]),
      ...popIn(r, "plaster", 0.7, 0.95),
      ...shut(r, 0.38, 0.48), ...wag(r, 0.82),
    ],
  },
  "vet-checkup": {
    label: "vet check-up: a stethoscope on the chest and a heartbeat",
    keyT: 0.4,
    svg: (t) => ground() + F(100, 160, 1, petFront(t))
      + `<g transform="translate(118 102)"><g data-a="heart" ${FB}><path d="M0 3 C-6 -3 -11 3 -6 8 L0 12 L6 8 C11 3 6 -3 0 3 Z" fill="${PK}" stroke-width="1.8"/></g></g>`
      + H(141.6, 135.7, 20, W, `<path d="M-40 -6 C-44 -36 0 -58 60 -40" fill="none" stroke-width="6"/><path d="M-40 -6 C-44 -36 0 -58 60 -40" fill="none" stroke="${GR}" stroke-width="2.8"/>`, "hand", `<circle cx="-40" cy="0" r="8" fill="${W}"/><circle cx="-40" cy="0" r="3.5" fill="${GR}" stroke-width="1.4"/>`),
    anim: (r) => [
      ...play(r, "hand", [[0, { transform: tr(24, -10), opacity: 0 }], [0.08, { transform: tr(18, -8), opacity: 1 }], [0.26, { transform: tr(0, 0) }], [0.8, { transform: tr(0, 0) }], [0.92, { transform: tr(24, -10), opacity: 1 }], [0.97, { opacity: 0 }]]),
      ...play(r, "heart", [[0, { transform: "scale(0)", opacity: 0 }], [0.32, { transform: "scale(0)", opacity: 0 }], [0.36, { transform: "scale(1)", opacity: 1 }], [0.4, { transform: "scale(1.35)" }], [0.44, { transform: "scale(1)" }], [0.48, { transform: "scale(1.35)" }], [0.52, { transform: "scale(1)" }], [0.6, { transform: "scale(1)" }], [0.64, { transform: "scale(1.35)" }], [0.68, { transform: "scale(1)" }], [0.72, { transform: "scale(1.35)" }], [0.76, { transform: "scale(1)", opacity: 1 }], [0.82, { transform: "scale(0)", opacity: 0 }]]),
      ...blink(r, [0.6]), ...wag(r, 0.84),
    ],
  },
};

/** The animated default: a groomer's/vet's hand performs the service, line-art on white, looping
 * every 2.8s. Pauses off-screen (IntersectionObserver) and freezes at the scene's key moment under
 * reduced motion / low-power devices — callers should show the static Style A fallback instead in
 * those cases (see ServiceIllustration.tsx), this component only handles the animated path.
 * No own `role="img"` — the caller owns the single accessible wrapper so the two illustration
 * layers (animated/static) present one consistent DOM shape for ServicesPage's fly-to-cart clone. */
export function ServiceActionScene({ sku, petType }: { sku: ActionSku; petType: "dog" | "cat" }) {
  const hostRef = useRef<HTMLDivElement>(null);
  const animsRef = useRef<Animation[]>([]);
  const visibleRef = useRef(false);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;

    const sc = SCENES[sku] || SCENES["bath-blow-dry"];
    animsRef.current.forEach((a) => a.cancel());
    host.innerHTML = `<svg viewBox="0 0 240 180" width="100%" height="100%" aria-hidden="true" style="display:block;overflow:hidden" fill="${W}" stroke="${INK}" stroke-width="${ROOT_STROKE}" stroke-linecap="round" stroke-linejoin="round">${sc.svg(petType)}</svg>`;
    const root = host.firstElementChild as unknown as SVGElement;
    root.querySelectorAll("[data-scaled] *").forEach((el) => el.setAttribute("vector-effect", "non-scaling-stroke"));
    animsRef.current = sc.anim(root, petType);
    sync();

    const io = new IntersectionObserver(([e]) => { visibleRef.current = e.isIntersecting; sync(); }, { threshold: 0.1 });
    io.observe(host);

    function sync() {
      const red = isReduced() || isLowPower();
      animsRef.current.forEach((a) => {
        if (red) { a.currentTime = sc.keyT * D; a.pause(); }
        else if (!visibleRef.current) a.pause();
        else a.play();
      });
    }

    return () => { io.disconnect(); animsRef.current.forEach((a) => a.cancel()); animsRef.current = []; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sku, petType]);

  return <div ref={hostRef} aria-hidden="true" style={{ position: "relative", width: "100%", aspectRatio: "4/3" }} />;
}
