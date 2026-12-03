import { api } from "./client";

export interface GeoReverse { pincode: string | null; area: string | null; city: string | null; lat: number; lng: number }
export interface GeoServiceable { serviceable: boolean; message: string | null }

const S = "geo";
export const geo = {
  reverse: (lat: number, lng: number) => api<GeoReverse>(S, `/reverse?lat=${lat}&lng=${lng}`),
  serviceable: (pincode: string) => api<GeoServiceable>(S, `/serviceable?pincode=${pincode}`),
};
