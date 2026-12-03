import { api } from "./client";

export type BundleVertical = "fresh_food" | "grooming" | "accessory";
export interface BundleItem { id: string; vertical: BundleVertical; label: string; qty: number; value_paise: number | null }
export interface Bundle { id: string; name: string; price_paise: number; value_paise: number; end_at: string; items: BundleItem[] }
export interface BundleAddress { label?: string; line1: string; line2?: string; landmark?: string; city: string; pincode: string; lat?: number; lng?: number }
export interface BundleSubOrder { id: string; vertical: BundleVertical; status: string; note: string | null }
export interface BundleOrder { id: string; bundle_id: string; status: string; total_paise: number; discount_paise: number; coupon_code: string | null; created_at: string; sub_orders: BundleSubOrder[] }

const S = "bundles";
export const bundles = {
  /** The currently running Christmas Bundle, or null if none — the strip hides itself when null. */
  active: () => api<Bundle | null>(S, "/active"),
  createOrder: (
    token: string,
    body: {
      pet_id: string;
      pet_snapshot: { name: string; type: string; breed: string };
      address: BundleAddress;
      grooming_slot_id: string;
      accessory_bundle_item_id?: string;
      coupon_code?: string;
      customer_phone?: string;
    },
  ) => api<BundleOrder>(S, "/orders", { body, token }),
  payMock: (token: string, orderId: string) => api<BundleOrder>(S, `/orders/${orderId}/pay/mock`, { method: "POST", body: {}, token }),
  mine: (token: string) => api<BundleOrder[]>(S, "/orders/me", { token }),
};
