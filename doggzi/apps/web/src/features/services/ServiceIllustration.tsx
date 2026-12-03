import { illustrationSrc, type StyleASku } from "@/content/illustrations";
import { useLowPower, useReduced } from "@/lib/reducedMotion";
import { ServiceActionScene } from "./ServiceActionScene";

/** A single Style A scene: animated line-art (groomer's/vet's hand doing the action) by default,
 * falling back to the static pre-rendered SVG under prefers-reduced-motion or on a low-power
 * device. One stable `role="img"` wrapper regardless of which layer renders, so the fly-to-cart
 * clone in ServicesPage.tsx (`scene.firstChild.cloneNode(true)`) keeps working either way. */
export function ServiceIllustration({ sku, petType, label }: { sku: StyleASku; petType: "dog" | "cat"; label: string }) {
  const reduced = useReduced();
  const lowPower = useLowPower();
  const static_ = reduced || lowPower;

  return (
    <span role="img" aria-label={label} style={{ display: "block", width: "100%", height: "100%" }}>
      {static_ ? (
        <img src={illustrationSrc(sku, petType)} alt="" loading="lazy" decoding="async" width={400} height={300} style={{ display: "block", width: "100%", height: "100%", objectFit: "contain" }} />
      ) : (
        <ServiceActionScene sku={sku} petType={petType} />
      )}
    </span>
  );
}
