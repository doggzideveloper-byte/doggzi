import { api } from "./client";
import type { PetType } from "./petProfile";

export type ItemGroup = "package" | "spa" | "training" | "boarding" | "pickup";
export type PriceMode = "fixed" | "on_request" | "availability";
export interface ServiceItem {
  id: string;
  slug: string;
  group: ItemGroup;
  name: string;
  price_paise: number | null;
  price_mode: PriceMode;
  scene_key: string;
  pet_types: PetType[];
  includes: string[];
  sort_order: number;
}
export interface Slot { id: string; starts_at: string; ends_at: string; available: boolean }
export interface Address { label?: string; line1: string; line2?: string; landmark?: string; city: string; pincode: string; lat?: number; lng?: number }
export interface Booking {
  id: string;
  pet_id: string;
  slot: Slot;
  address: Address;
  status: "payment_pending" | "requested" | "confirmed" | "completed" | "cancelled" | "expired";
  total_paise: number;
  discount_paise: number;
  coupon_code: string | null;
  items: { slug: string; name: string; price_paise_at_booking: number }[];
  notes: string | null;
  created_at: string;
  is_guest: boolean;
  phone_verified: boolean;
}
export interface BookingPayment { mode: "mock" | "razorpay"; amount_paise: number; currency: string; razorpay_order_id: string | null; razorpay_key_id: string | null }

const S = "booking";
export const booking = {
  catalog: (petType: PetType) => api<{ items: ServiceItem[] }>(S, `/catalog?pet_type=${petType}`),
  slots: (date: string) => api<Slot[]>(S, `/slots?date=${date}`),
  create: (token: string, body: { pet_id: string; slot_id: string; item_slugs: string[]; address: Address; notes?: string; coupon_code?: string; client_total_paise?: number; customer_name?: string; customer_email?: string }) =>
    api<{ booking: Booking; payment: BookingPayment }>(S, "/bookings", { body, token }),
  payMock: (token: string, bookingId: string) => api<Booking>(S, `/bookings/${bookingId}/pay/mock`, { method: "POST", token }),
  payVerify: (token: string, bookingId: string, body: { razorpay_payment_id: string; razorpay_signature: string }) =>
    api<Booking>(S, `/bookings/${bookingId}/pay/verify`, { method: "POST", body, token }),
  mine: (token: string) => api<Booking[]>(S, "/bookings/me", { token }),
};
