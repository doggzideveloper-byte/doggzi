import { api } from "./client";

export interface SavedAddress {
  id: string;
  label: string | null;
  line1: string;
  line2: string | null;
  landmark: string | null;
  city: string;
  pincode: string;
  lat: number | null;
  lng: number | null;
  is_default: boolean;
  created_at: string;
}
export interface AddressIn {
  label?: string | null;
  line1: string;
  line2?: string | null;
  landmark?: string | null;
  city: string;
  pincode: string;
  lat?: number | null;
  lng?: number | null;
  is_default?: boolean;
}

const S = "pet-profile";
export const addresses = {
  /** Logged-in customers only -- guests keep using the device-local address list. */
  mine: (token: string) => api<SavedAddress[]>(S, "/addresses", { token }),
  add: (token: string, body: AddressIn) => api<SavedAddress>(S, "/addresses", { body, token }),
  remove: (token: string, id: string) => api<void>(S, `/addresses/${id}`, { method: "DELETE", token }),
  makeDefault: (token: string, id: string) => api<SavedAddress>(S, `/addresses/${id}/default`, { method: "PATCH", token }),
};
