/** Shared by every address form (Services booking, Marketplace checkout, the Christmas Bundle). */

/** DRAFT city-from-pincode heuristic — same ranges as the serviceable-pincode lists. */
export const cityFor = (pin: string): string => (pin.startsWith("122") ? "Gurgaon" : pin.startsWith("201") ? "Noida" : pin.startsWith("110") ? "Delhi" : "Delhi NCR");

export interface AddrLike { line1: string; line2?: string | null; landmark?: string | null; pincode: string }

/** One-line address summary, e.g. "Flat 12B, Sector 56, Near the park, 122011". */
export const addrText = (a: AddrLike): string => [a.line1, a.line2, a.landmark && `Near ${a.landmark}`, a.pincode].filter(Boolean).join(", ");
