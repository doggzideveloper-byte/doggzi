import { useEffect, useRef, useState } from "react";
import { bundles, type Bundle } from "@/lib/api/bundles";
import { inrPaise } from "@/lib/format";
import { isReduced } from "@/lib/reducedMotion";
import { BundleModal } from "./BundleModal";
import s from "./bundle.module.css";

/** Falling-snow positions: [x%, y%, size-px]. Ported from the Claude Design spec verbatim. */
const FLAKES: [number, number, number][] = [
  [6, 18, 4], [14, 62, 3], [22, 30, 5], [33, 70, 3], [41, 12, 4], [52, 55, 3],
  [60, 25, 5], [68, 66, 3], [77, 15, 4], [86, 50, 3], [93, 28, 4],
];

/** Thin festive banner between the header and the Choose cards. Renders nothing while the active
 * bundle hasn't loaded or none is running. Tapping opens BundleModal; price comes from /active,
 * never hard-coded. Decorative loops (snow, bow wiggle, twinkle) are skipped entirely under
 * prefers-reduced-motion. */
export function ChristmasStrip() {
  const [bundle, setBundle] = useState<Bundle | null>(null);
  const [open, setOpen] = useState(false);
  const bowRef = useRef<SVGGElement>(null);
  const twinkleRef = useRef<SVGSVGElement>(null);
  const flakeRefs = useRef<(HTMLSpanElement | null)[]>([]);

  useEffect(() => {
    let live = true;
    bundles.active().then((b) => live && setBundle(b)).catch(() => undefined);
    return () => void (live = false);
  }, []);

  useEffect(() => {
    if (!bundle || isReduced()) return;
    const anims: Animation[] = [];
    if (bowRef.current)
      anims.push(bowRef.current.animate(
        [{ transform: "rotate(0)" }, { transform: "rotate(-12deg)", offset: 0.06 }, { transform: "rotate(10deg)", offset: 0.12 }, { transform: "rotate(-6deg)", offset: 0.18 }, { transform: "rotate(0)", offset: 0.24 }, { transform: "rotate(0)" }],
        { duration: 2800, iterations: Infinity, easing: "ease-in-out" },
      ));
    if (twinkleRef.current)
      anims.push(twinkleRef.current.animate(
        [{ transform: "scale(0)", opacity: 0 }, { transform: "scale(1) rotate(20deg)", opacity: 1, offset: 0.2 }, { transform: "scale(0)", opacity: 0, offset: 0.45 }, { transform: "scale(0)", opacity: 0 }],
        { duration: 2800, iterations: Infinity, delay: 300 },
      ));
    flakeRefs.current.forEach((f, i) => {
      if (!f) return;
      anims.push(f.animate(
        [{ transform: "translateY(-16px)", opacity: 0 }, { opacity: 0.8, offset: 0.2 }, { opacity: 0.8, offset: 0.7 }, { transform: "translateY(40px)", opacity: 0 }],
        { duration: 3200 + (i % 4) * 700, iterations: Infinity, delay: -i * 530, easing: "linear" },
      ));
    });
    return () => anims.forEach((a) => a.cancel());
  }, [bundle]);

  if (!bundle) return null;

  return (
    <>
      <div className={s.wrap}>
        <button
          type="button"
          className={s.strip}
          onClick={() => setOpen(true)}
          aria-haspopup="dialog"
          aria-label={`Christmas Bundle, ${inrPaise(bundle.price_paise)}. Tap to open`}
        >
          {FLAKES.map(([x, y, size], i) => (
            <span key={i} ref={(el) => { flakeRefs.current[i] = el; }} aria-hidden="true" className={s.flake} style={{ left: `${x}%`, top: `${y}%`, width: size, height: size }} />
          ))}
          <span aria-hidden="true" className={s.disc}>
            <svg viewBox="0 0 160 150" style={{ width: "72%", overflow: "visible" }} stroke="var(--dz-ink)" strokeWidth={7} strokeLinejoin="round">
              <rect x="22" y="62" width="116" height="80" rx="8" fill="var(--dz-orange)" />
              <rect x="71" y="62" width="18" height="80" fill="var(--dz-pink)" />
              <rect x="14" y="40" width="132" height="26" rx="8" fill="var(--dz-orange)" />
              <rect x="71" y="40" width="18" height="26" fill="var(--dz-pink)" />
              <g ref={bowRef} style={{ transformBox: "fill-box", transformOrigin: "center" }}>
                <path d="M80 40c-8-20-38-22-33-4 3 11 24 9 33 4z" fill="var(--dz-pink)" />
                <path d="M80 40c8-20 38-22 33-4-3 11-24 9-33 4z" fill="var(--dz-pink)" />
              </g>
            </svg>
            <svg ref={twinkleRef} viewBox="0 0 20 20" aria-hidden="true" className={s.twinkle}>
              <path d="M10 0c1 6 3 8 10 10-7 2-9 4-10 10-1-6-3-8-10-10 7-2 9-4 10-10z" fill="var(--dz-paper)" stroke="var(--dz-ink)" strokeWidth={1.6} />
            </svg>
          </span>
          <span className={s.textWrap}>
            <span className={s.title}>Christmas Bundle</span>
            <span className={s.sub}><span className={s.dash} aria-hidden="true">— </span>{inrPaise(bundle.price_paise)} · Tap to open</span>
          </span>
          <span aria-hidden="true" className={s.arrow}>→</span>
        </button>
      </div>
      {open && <BundleModal bundle={bundle} onClose={() => setOpen(false)} />}
    </>
  );
}
