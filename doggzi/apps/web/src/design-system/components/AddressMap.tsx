import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

/** Gurgaon-ish default centre, used only until a real lat/lng is known. */
const FALLBACK = { lat: 28.4595, lng: 77.0266 };

const pinIcon = L.divIcon({
  className: "",
  html: `<svg width="36" height="46" viewBox="0 0 36 46" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M18 2C9.16 2 2 9.16 2 18c0 12.6 16 26 16 26s16-13.4 16-26c0-8.84-7.16-16-16-16Z" fill="var(--dz-orange,#F65322)" stroke="var(--dz-ink,#141210)" stroke-width="2.4"/>
    <circle cx="18" cy="18" r="6" fill="var(--dz-paper,#FFFBF2)" stroke="var(--dz-ink,#141210)" stroke-width="2"/>
  </svg>`,
  iconSize: [36, 46],
  iconAnchor: [18, 44],
});

export interface AddressMapProps {
  lat: number | null;
  lng: number | null;
  onMove: (lat: number, lng: number) => void;
  className?: string;
}

/** A small draggable-pin map (OpenStreetMap tiles, no API key). Drag the pin to fine-tune the exact
 * drop point; the pincode/area fields don't change on their own -- re-run "Use my current location"
 * or edit them by hand if the pin moves to a different area. */
export function AddressMap({ lat, lng, onMove, className }: AddressMapProps) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const marker = useRef<L.Marker | null>(null);

  useEffect(() => {
    if (!el.current || map.current) return;
    const start = lat != null && lng != null ? { lat, lng } : FALLBACK;
    const m = L.map(el.current, { attributionControl: false, zoomControl: true }).setView(start, 15);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19 }).addTo(m);
    L.control.attribution({ prefix: false }).addAttribution('&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>').addTo(m);
    const mk = L.marker(start, { draggable: true, icon: pinIcon }).addTo(m);
    mk.on("dragend", () => { const p = mk.getLatLng(); onMove(p.lat, p.lng); });
    map.current = m;
    marker.current = mk;
    return () => { m.remove(); map.current = null; marker.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // External updates (e.g. "Use my current location") re-centre the map and pin without a remount.
  useEffect(() => {
    if (!map.current || !marker.current || lat == null || lng == null) return;
    marker.current.setLatLng({ lat, lng });
    map.current.setView({ lat, lng }, 15);
  }, [lat, lng]);

  return <div ref={el} role="group" aria-label="Drag the pin to your exact location" className={className} style={{ height: "12rem", borderRadius: "var(--r-md)", overflow: "hidden", border: "var(--stroke)" }} />;
}
