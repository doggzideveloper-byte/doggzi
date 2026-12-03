import { api } from "./client";

export type CouponScope = "services" | "marketplace" | "bundle";
export type CouponReason = "not_found" | "not_active" | "expired" | "min_order" | "scope_mismatch" | "limit_reached" | "first_order_only";
export interface CouponValidation { valid: boolean; reason: CouponReason | null; message: string | null; discount_paise: number }

const S = "coupons";
export const coupons = {
  validate: (token: string, body: { code: string; scope: CouponScope; subtotal_paise: number }) => api<CouponValidation>(S, "/validate", { body, token }),
};
