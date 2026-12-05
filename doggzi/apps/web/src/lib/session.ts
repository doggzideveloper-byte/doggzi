import { createStore } from "./store";
import type { Guest, User } from "./api/auth";
import type { Address } from "./api/booking";

/** Logged-in user after OTP. Phase 1 keeps the JWT in localStorage. */
export const sessionStore = createStore<{ token: string; user: User } | null>("dz.session", null);
export const useSession = () => sessionStore.use();
export const addressesStore = createStore<Address[]>("dz.addresses", []);
/** Guest checkout (no OTP): never treated as "logged in" anywhere else in the app. Cleared once the
 * order/booking is placed -- it's a per-checkout identity, not a persistent one. */
export const guestStore = createStore<{ token: string; guest: Guest } | null>("dz.guest", null);
export const useGuest = () => guestStore.use();
