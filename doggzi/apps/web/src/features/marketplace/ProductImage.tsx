import { useState } from "react";
import { Skeleton } from "@/design-system/components";
import type { MListing } from "@/lib/api/market";
import { CategoryTile } from "./CategoryTile";
import s from "./mk.module.css";

/**
 * A listing's real photo (vendor-uploaded or barcode-imported), in a fixed 1:1 frame with
 * object-fit: contain on a paper background — so photos never crop, stretch or leave uneven
 * gaps across a grid. Falls back to the branded CategoryTile illustration when no approved
 * photo exists, in the SAME 1:1 frame, so every card in a grid is the same height either way.
 */
export function ProductImage({ item, size = 640, large, muted }: { item: MListing; size?: 320 | 640 | 1200; large?: boolean; muted?: boolean }) {
  const img = item.images?.[0];
  const [loaded, setLoaded] = useState(false);
  return (
    <div className={s.photoFrame} data-large={large || undefined}>
      {img ? (
        <>
          {!loaded && <Skeleton w="100%" h="100%" style={{ position: "absolute", inset: 0 }} />}
          <img src={`${img.url}-${size}.webp`} alt={item.name} loading="lazy" onLoad={() => setLoaded(true)} style={{ opacity: loaded ? 1 : 0 }} />
        </>
      ) : (
        <CategoryTile category={item.category} brand={item.brand} large={large} muted={muted} />
      )}
    </div>
  );
}
