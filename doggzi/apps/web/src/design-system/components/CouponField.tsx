import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { coupons, type CouponScope } from "@/lib/api/coupons";
import { inrPaise } from "@/lib/format";

export interface AppliedCoupon { code: string; discountPaise: number }

/** "Have a coupon code?" field shared by Services, Marketplace and the Christmas Bundle
 * checkouts. Auto-fills and auto-applies from ?coupon= in the URL. The discount shown here is a
 * preview — the server always recomputes and re-validates at order creation. */
export function CouponField({ scope, subtotalPaise, token, applied, onApplied }: {
  scope: CouponScope;
  subtotalPaise: number;
  token: string | null;
  applied: AppliedCoupon | null;
  onApplied: (v: AppliedCoupon | null) => void;
}) {
  const [params] = useSearchParams();
  const [code, setCode] = useState(applied?.code || "");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const autoTried = useRef(false);

  const apply = async (raw: string) => {
    const trimmed = raw.trim();
    if (!trimmed || !token) return;
    setBusy(true);
    setErr(null);
    try {
      const r = await coupons.validate(token, { code: trimmed, scope, subtotal_paise: subtotalPaise });
      if (r.valid) onApplied({ code: trimmed.toUpperCase(), discountPaise: r.discount_paise });
      else { onApplied(null); setErr(r.message || "That code isn't valid."); }
    } catch {
      setErr("Couldn't check that code. Try again.");
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    const fromUrl = params.get("coupon");
    if (fromUrl && !autoTried.current && token) {
      autoTried.current = true;
      setCode(fromUrl);
      void apply(fromUrl);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  if (applied) {
    return (
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "0.625rem", padding: "0.625rem 0.875rem", background: "var(--dz-green-100)", border: "var(--stroke)", borderRadius: "var(--r-md)" }}>
        <span style={{ fontSize: "0.9375rem", fontWeight: 600 }}>{applied.code} applied · −{inrPaise(applied.discountPaise)}</span>
        <button type="button" onClick={() => { onApplied(null); setCode(""); setErr(null); }} style={{ background: "none", border: 0, textDecoration: "underline", cursor: "pointer", font: "inherit", fontWeight: 600, color: "var(--dz-ink)" }}>Remove</button>
      </div>
    );
  }

  return (
    <form onSubmit={(e) => { e.preventDefault(); void apply(code); }} style={{ display: "flex", flexDirection: "column", gap: "0.375rem" }}>
      <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem", fontSize: "0.875rem", fontWeight: 500 }}>
        Have a coupon code?
        <span style={{ display: "flex", gap: "0.5rem" }}>
          <input
            value={code}
            onChange={(e) => { setCode(e.target.value.toUpperCase()); setErr(null); }}
            placeholder="e.g. WELCOME50"
            style={{ flex: 1, minWidth: 0, height: "2.75rem", padding: "0 0.875rem", font: "500 0.9375rem var(--font-body)", color: "var(--dz-ink)", background: "var(--dz-paper)", border: "var(--stroke)", borderRadius: "0.875rem", outline: "none" }}
          />
          <button type="submit" disabled={!code.trim() || busy || !token} style={{ height: "2.75rem", padding: "0 1rem", fontWeight: 600, borderRadius: "var(--r-pill)", border: "var(--stroke)", background: "var(--dz-cream)", cursor: "pointer", flex: "none" }}>
            {busy ? "Checking…" : "Apply"}
          </button>
        </span>
      </label>
      {err && <p role="alert" style={{ margin: 0, fontSize: "0.8125rem", color: "var(--danger)" }}>{err}</p>}
    </form>
  );
}
