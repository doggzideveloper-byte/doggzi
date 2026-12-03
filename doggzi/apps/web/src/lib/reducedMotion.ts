// Moved to packages/ui (shared with apps/console).
export * from "@doggzi/ui/lib/reducedMotion";

import { useEffect, useState } from "react";

interface NetworkInformationLike { saveData?: boolean; effectiveType?: string; addEventListener?: (type: string, cb: () => void) => void; removeEventListener?: (type: string, cb: () => void) => void }
const connection = (): NetworkInformationLike | undefined => (navigator as unknown as { connection?: NetworkInformationLike }).connection;

/** True when the device looks too weak for the full animated Service Action scenes: few CPU cores,
 * Data Saver on, or a 2G-class network. Storefront only — the console never renders these
 * illustrations, so this doesn't belong in the shared packages/ui reducedMotion module. */
export function isLowPower(): boolean {
  if (typeof navigator === "undefined") return false;
  if (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 2) return true;
  const c = connection();
  if (c?.saveData) return true;
  if (c?.effectiveType && ["slow-2g", "2g"].includes(c.effectiveType)) return true;
  return false;
}

/** Reactive to Data Saver / network-type changes (core count can't change at runtime). */
export function useLowPower(): boolean {
  const [low, setLow] = useState(isLowPower);
  useEffect(() => {
    const c = connection();
    if (!c?.addEventListener) return;
    const onChange = () => setLow(isLowPower());
    c.addEventListener("change", onChange);
    return () => c.removeEventListener?.("change", onChange);
  }, []);
  return low;
}
