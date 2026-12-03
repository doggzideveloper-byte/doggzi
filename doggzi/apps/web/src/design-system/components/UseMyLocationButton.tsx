import { useState } from "react";
import { geo } from "@/lib/api/geo";
import { Button } from "./Button";

export interface LocationResult { pincode: string | null; area: string | null; city: string | null; lat: number; lng: number; serviceable: boolean; serviceableMessage: string | null }
type GeoState = "idle" | "locating" | "denied" | "timeout" | "error";

const MESSAGE: Record<GeoState, string | null> = {
  idle: null,
  locating: null,
  denied: "Location access was denied. You can still type your address below.",
  timeout: "That took too long. Try again, or type your address below.",
  error: "Couldn't get your location. Type your address below.",
};

/** Browser geolocation → reverse-geocode → fills pincode/area/city for the caller. Handles
 * allow/deny/timeout with an inline message (never a browser alert). */
export function UseMyLocationButton({ onFound, className }: { onFound: (r: LocationResult) => void; className?: string }) {
  const [state, setState] = useState<GeoState>("idle");

  const click = () => {
    if (!("geolocation" in navigator)) return setState("error");
    setState("locating");
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const r = await geo.reverse(pos.coords.latitude, pos.coords.longitude);
          let serviceable = true;
          let serviceableMessage: string | null = null;
          if (r.pincode) {
            try {
              const sv = await geo.serviceable(r.pincode);
              serviceable = sv.serviceable;
              serviceableMessage = sv.message;
            } catch {
              // advisory only — fall through, the address form's own check still applies on submit
            }
          }
          onFound({ ...r, serviceable, serviceableMessage });
          setState("idle");
        } catch {
          setState("error");
        }
      },
      (err) => setState(err.code === err.PERMISSION_DENIED ? "denied" : err.code === err.TIMEOUT ? "timeout" : "error"),
      { enableHighAccuracy: false, timeout: 10_000, maximumAge: 300_000 },
    );
  };

  return (
    <div className={className} style={{ display: "flex", flexDirection: "column", gap: "0.375rem" }}>
      <Button type="button" variant="secondary" size="sm" disabled={state === "locating"} onClick={click} style={{ alignSelf: "flex-start" }}>
        {state === "locating" ? "Finding you…" : "Use my current location"}
      </Button>
      {MESSAGE[state] && <p role="alert" style={{ margin: 0, fontSize: "0.8125rem", color: "var(--danger)" }}>{MESSAGE[state]}</p>}
    </div>
  );
}
