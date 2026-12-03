import { useRef, useState, type KeyboardEvent, type UIEvent } from "react";
import type { MListing } from "@/lib/api/market";
import { isReduced } from "@/lib/reducedMotion";
import { CategoryTile } from "./CategoryTile";
import s from "./mk.module.css";

/** Product-detail gallery: a horizontally-snapping track (real swipe on touch), thumbnails +
 * arrows on desktop, full keyboard support (←/→ on the main image). Falls back to the branded
 * illustration when a listing has no approved photos yet. */
export function ProductGallery({ item, muted }: { item: MListing; muted?: boolean }) {
  const images = item.images ?? [];
  const [active, setActive] = useState(0);
  const track = useRef<HTMLDivElement>(null);

  if (!images.length) {
    return (
      <div className={s.photoFrame} data-large="">
        <CategoryTile category={item.category} brand={item.brand} large muted={muted} />
      </div>
    );
  }

  const go = (i: number) => {
    const n = ((i % images.length) + images.length) % images.length;
    setActive(n);
    const el = track.current;
    if (el) el.scrollTo({ left: n * el.clientWidth, behavior: isReduced() ? "auto" : "smooth" });
  };
  const onScroll = (e: UIEvent<HTMLDivElement>) => {
    const el = e.currentTarget;
    if (el.clientWidth) setActive(Math.round(el.scrollLeft / el.clientWidth));
  };
  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.key === "ArrowRight") { e.preventDefault(); go(active + 1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); go(active - 1); }
  };

  const current = images[active];
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.625rem" }}>
      <div style={{ position: "relative" }}>
        <div ref={track} className={s.galMain} onScroll={onScroll} onKeyDown={onKeyDown} tabIndex={0} role="group" aria-roledescription="carousel" aria-label={`${item.name} photos, ${active + 1} of ${images.length}`}>
          {images.map((img, i) => (
            <img key={img.id} className={s.galSlide} src={`${img.url}-1200.webp`} alt={`${item.name} photo ${i + 1} of ${images.length}`} draggable={false} />
          ))}
        </div>
        {images.length > 1 && (
          <>
            <button type="button" className={s.galArrow} style={{ left: "0.5rem" }} aria-label="Previous photo" onClick={() => go(active - 1)}>‹</button>
            <button type="button" className={s.galArrow} style={{ right: "0.5rem" }} aria-label="Next photo" onClick={() => go(active + 1)}>›</button>
          </>
        )}
      </div>
      {images.length > 1 && (
        <div role="tablist" aria-label="Photo thumbnails" className={s.galThumbs}>
          {images.map((img, i) => (
            <button key={img.id} type="button" role="tab" aria-selected={i === active} className={s.galThumb} onClick={() => go(i)}>
              <img src={`${img.url}-320.webp`} alt="" />
            </button>
          ))}
        </div>
      )}
      {current.source === "open_pet_food_facts" && (current.attribution || current.licence) && (
        <p style={{ margin: 0, fontSize: "0.75rem", color: "var(--ink-75)" }}>{[current.attribution, current.licence].filter(Boolean).join(" · ")}</p>
      )}
    </div>
  );
}
