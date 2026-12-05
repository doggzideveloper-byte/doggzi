import { api } from "./client";

export interface User { id: string; phone: string; role: "USER" | "ADMIN" }
export interface Guest { id: string; name: string; phone: string; email: string | null }
const S = "auth";
export const auth = {
  /** dev_code is only returned when the server runs with OTP_DEV_ECHO=true (console provider). */
  requestOtp: (phone: string) => api<{ sent: boolean; expires_in: number; dev_code?: string }>(S, "/otp/request", { body: { phone } }),
  verifyOtp: (phone: string, code: string) => api<{ access_token: string; token_type: string; user: User }>(S, "/otp/verify", { body: { phone, code } }),
  me: (token: string) => api<User>(S, "/me", { token }),
  /** No OTP: callable any time before paying -- "Change number" is just calling this again.
   * The lead_* fields save this contact as a lead (even if the customer never pays). */
  guestToken: (name: string, phone: string, email?: string, lead?: { source: "marketplace" | "services" | "fresh_food"; cartValuePaise?: number; pincode?: string; step?: string }) =>
    api<{ access_token: string; token_type: string; guest: Guest }>(S, "/guest", {
      body: { name, phone, email, lead_source: lead?.source, lead_cart_value_paise: lead?.cartValuePaise, lead_pincode: lead?.pincode, lead_step: lead?.step },
    }),
};
