import { useEffect, useRef, useState } from "react";
import { CouponField, UseMyLocationButton, type AppliedCoupon } from "@/design-system/components";
import { css } from "@/design-system/motion";
import { SERVICEABLE_PINCODES } from "@/content/services";
import { useSlots } from "@/features/services/data";
import f from "@/features/services/sv.module.css";
import { addrText, cityFor } from "@/lib/address";
import { ApiError, isUnreachable } from "@/lib/api/client";
import { auth } from "@/lib/api/auth";
import type { Address } from "@/lib/api/booking";
import { bundles, type Bundle, type BundleOrder } from "@/lib/api/bundles";
import { petProfile } from "@/lib/api/petProfile";
import { inrPaise, istDate, istYmd, possessive } from "@/lib/format";
import { passportStore, usePetOrDefault } from "@/lib/passport";
import { isReduced } from "@/lib/reducedMotion";
import { addressesStore, sessionStore, useSession } from "@/lib/session";
import s from "./bundle.module.css";

const TOTAL = 2700; // ms — matches ChristmasBundle.dc.html's reveal timeline exactly.
const STEPS = ["address", "slot", "accessory", "verify", "review", "done"] as const;
type Step = (typeof STEPS)[number];
const LEG_LABEL: Record<string, string> = { fresh_food: "Fresh food", grooming: "Grooming", accessory: "Accessory" };
const LEG_STATUS: Record<string, string> = { pending_dispatch: "Arranged — we'll confirm by WhatsApp", created: "Booked", failed: "We'll confirm this by phone shortly" };
const jwtLive = (t: string) => {
  try { return JSON.parse(atob(t.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).exp * 1000 > Date.now() + 60_000; } catch { return false; }
};

const LEAF = (
  <path d="M15 16c-2-3 2-5 0-8M24 14c-2-3 2-5 0-8M33 16c-2-3 2-5 0-8" fill="none" />
);
function ItemIcon({ vertical }: { vertical: string }) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true" style={{ width: "2.75rem", height: "2.75rem" }} stroke="var(--dz-ink)" strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round">
      {vertical === "fresh_food" && (
        <>
          {LEAF}
          <path d="M10 26c2-6 8-8 13-6 4-4 11-2 14 6" fill="var(--dz-cream)" />
          <path d="M5 26h38c0 10-8 16-19 16S5 36 5 26z" fill="var(--dz-orange)" />
        </>
      )}
      {vertical === "grooming" && (
        <>
          <rect x="7" y="9" width="34" height="9" rx="3" fill="var(--dz-green)" />
          <path d="M11 18v14M16 18v14M21 18v14M26 18v14M31 18v14M36 18v10" fill="none" />
          <circle cx="35" cy="38" r="4" fill="var(--dz-paper)" />
        </>
      )}
      {vertical === "accessory" && (
        <>
          <path d="M5 14h38L24 38z" fill="var(--dz-pink)" />
          <path d="M5 14h38" fill="none" />
          <circle cx="24" cy="24" r="4" fill="var(--dz-paper)" />
        </>
      )}
    </svg>
  );
}

/** The full Christmas Bundle experience: gift-box reveal (ported from ChristmasBundle.dc.html,
 * same 2700ms timeline and easings) → checkout (address → grooming slot → accessory choice →
 * coupon → phone verify → pay) → confirmation. Reduced motion skips straight to the final frame
 * and only fades the dialog in/out. */
export function BundleModal({ bundle, onClose }: { bundle: Bundle; onClose: () => void }) {
  const { pet } = usePetOrDefault();
  const session = useSession();
  const loggedIn = !!session && jwtLive(session.token);

  const [revealed, setRevealed] = useState(false);
  const [phase, setPhase] = useState<"reveal" | "checkout">("reveal");
  const [step, setStep] = useState<Step>("address");
  const [addrs, setAddrs] = useState<Address[]>(() => addressesStore.get());
  const [addr, setAddr] = useState<Address | null>(null);
  const [af, setAf] = useState({ line1: "", area: "", pin: "", landmark: "" });
  const [afErr, setAfErr] = useState<string | null>(null);
  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [date, setDate] = useState<string | null>(null);
  const [slot, setSlot] = useState<{ id: string; label: string } | null>(null);
  const [accessory, setAccessory] = useState<Bundle["items"][number] | null>(null);
  const [coupon, setCoupon] = useState<AppliedCoupon | null>(null);
  const [phone, setPhone] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [devCode, setDevCode] = useState("");
  const [otp, setOtp] = useState("");
  const [otpErr, setOtpErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [order, setOrder] = useState<BundleOrder | null>(null);

  const overlayRef = useRef<HTMLDivElement>(null);
  const dialogRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const boxRef = useRef<SVGGElement>(null);
  const lidRef = useRef<SVGGElement>(null);
  const sparkleRef = useRef<SVGGElement>(null);
  const itemRefs = useRef<(HTMLDivElement | null)[]>([]);
  const priceRef = useRef<HTMLDivElement>(null);
  const btnRef = useRef<HTMLButtonElement>(null);

  const accessoryItems = bundle.items.filter((i) => i.vertical === "accessory");
  const needsAccessoryChoice = accessoryItems.length > 1;
  const steps = STEPS.filter((st) => st !== "accessory" || needsAccessoryChoice);
  const slots = useSlots(date, false);
  const dates = Array.from({ length: 14 }, (_, i) => {
    const d = new Date(Date.now() + i * 86400000);
    return { k: istYmd(d), wd: i === 0 ? "Today" : istDate(d, { weekday: "short" }), day: istDate(d, { day: "numeric" }), mon: istDate(d, { month: "short" }) };
  });
  const payable = Math.max(0, bundle.price_paise - (coupon?.discountPaise || 0));

  // Open: fade/scale the dialog in, run the gift-box reveal timeline (skipped under reduced motion).
  useEffect(() => {
    document.body.style.overflow = "hidden";
    closeRef.current?.focus({ preventScroll: true });
    if (isReduced()) {
      setRevealed(true);
      return () => { document.body.style.overflow = ""; };
    }
    overlayRef.current?.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 220, easing: css.easeOut, fill: "backwards" });
    dialogRef.current?.animate([{ transform: "scale(.86)", opacity: 0 }, { transform: "scale(1)", opacity: 1 }], { duration: 380, easing: css.bouncy, fill: "backwards" });
    boxRef.current?.animate(
      [{ transform: "rotate(0)" }, { transform: "rotate(6deg)", offset: 0.25 }, { transform: "rotate(-4deg)", offset: 0.5 }, { transform: "rotate(2deg)", offset: 0.75 }, { transform: "rotate(0)" }],
      { duration: 320, delay: 420, easing: css.easeOut, fill: "backwards" },
    );
    lidRef.current?.animate([{ transform: "translate(0,0) rotate(0)" }, { transform: "translate(-14px,-52px) rotate(-18deg)" }], { duration: 380, delay: 750, easing: css.bouncy, fill: "both" });
    sparkleRef.current?.animate([{ transform: "scale(0)", opacity: 0 }, { transform: "scale(1)", opacity: 1 }], { duration: 420, delay: 820, easing: css.bouncy, fill: "both" });
    sparkleRef.current?.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 600, delay: 1600, easing: css.easeOut, fill: "forwards" });
    itemRefs.current.forEach((el, i) => el?.animate(
      [{ transform: "translateY(40px) scale(.3)", opacity: 0 }, { transform: "translateY(0) scale(1)", opacity: 1 }],
      { duration: 460, delay: 1000 + i * 230, easing: css.bouncy, fill: "both" },
    ));
    priceRef.current?.animate([{ transform: "translateY(18px)", opacity: 0 }, { transform: "translateY(0)", opacity: 1 }], { duration: 400, delay: 2000, easing: css.easeOut, fill: "both" });
    btnRef.current?.animate([{ transform: "scale(.6)", opacity: 0 }, { transform: "scale(1)", opacity: 1 }], { duration: 380, delay: 2250, easing: css.bouncy, fill: "both" });
    const timer = setTimeout(() => setRevealed(true), TOTAL);
    return () => { document.body.style.overflow = ""; clearTimeout(timer); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const close = () => {
    const d = dialogRef.current;
    if (isReduced() || !d) return onClose();
    d.animate([{ transform: "scale(1)", opacity: 1 }, { transform: "scale(.9)", opacity: 0 }], { duration: 180, easing: css.easeOut, fill: "forwards" }).onfinish = onClose;
    overlayRef.current?.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 180, easing: css.easeOut, fill: "forwards" });
  };

  const getBundle = () => { setPhase("checkout"); setStep("address"); };

  const next = () => {
    const i = steps.indexOf(step);
    let nx = steps[i + 1];
    if (nx === "verify" && loggedIn) nx = steps[steps.indexOf("verify") + 1];
    setStep(nx);
  };
  const back = () => {
    const i = steps.indexOf(step);
    let pv = steps[i - 1];
    if (pv === "verify" && loggedIn) pv = steps[steps.indexOf("verify") - 1];
    if (pv) setStep(pv);
  };

  const saveAddr = (e: React.FormEvent) => {
    e.preventDefault();
    if (!af.line1.trim() || !af.area.trim()) return setAfErr("Add your house/flat and area.");
    if (!/^\d{6}$/.test(af.pin)) return setAfErr("Enter a 6-digit pincode.");
    if (!SERVICEABLE_PINCODES.includes(af.pin)) return setAfErr("We don't come to this pincode yet. Ask us on WhatsApp.");
    const a: Address = { line1: af.line1.trim(), line2: af.area.trim(), landmark: af.landmark.trim() || undefined, city: cityFor(af.pin), pincode: af.pin, lat: coords?.lat, lng: coords?.lng };
    const list = [...addrs, a];
    addressesStore.set(list);
    setAddrs(list);
    setAddr(a);
    setAf({ line1: "", area: "", pin: "", landmark: "" });
  };

  const digits = phone.replace(/\D/g, "");
  const sendOtp = async () => {
    setOtpErr(null);
    setBusy(true);
    try {
      const r = await auth.requestOtp(`+91${digits}`);
      setDevCode(r.dev_code || "");
      setOtpSent(true);
      setOtp("");
    } catch (e) {
      setOtpErr(e instanceof ApiError && e.status === 429 ? "Too many codes. Wait a minute and try again." : e instanceof Error ? e.message : "Couldn't send the code.");
    } finally {
      setBusy(false);
    }
  };
  const verify = async () => {
    setOtpErr(null);
    setBusy(true);
    try {
      const r = await auth.verifyOtp(`+91${digits}`, otp);
      sessionStore.set({ token: r.access_token, user: r.user });
      const g = passportStore.get()?.guest_token;
      if (g) await petProfile.claim(r.access_token, g).catch(() => undefined);
      setStep("review");
    } catch (e) {
      setOtpErr(e instanceof ApiError && e.status === 400 ? "That code doesn't match. Try again." : e instanceof Error ? e.message : "Couldn't verify.");
    } finally {
      setBusy(false);
    }
  };

  const ensurePetId = async (): Promise<string> => {
    const cur = passportStore.get();
    if (cur?.pet_id) return cur.pet_id;
    const r = await petProfile.createGuest({ name: pet.name, type: pet.type, breed_id: cur?.breed_id || null });
    passportStore.set((p) => (p ? { ...p, pet_id: r.pet.id, guest_token: r.guest_token } : p));
    const sess = sessionStore.get();
    if (sess) await petProfile.claim(sess.token, r.guest_token).catch(() => undefined);
    return r.pet.id;
  };

  const request = async () => {
    setErr(null);
    setBusy(true);
    try {
      const petId = await ensurePetId();
      const accessoryId = needsAccessoryChoice ? accessory?.id : accessoryItems[0]?.id;
      const token = sessionStore.get()!.token;
      const created = await bundles.createOrder(token, {
        pet_id: petId,
        pet_snapshot: { name: pet.name, type: pet.type, breed: pet.breed },
        address: addr!,
        grooming_slot_id: slot!.id,
        accessory_bundle_item_id: accessoryId,
        coupon_code: coupon?.code,
        customer_phone: sessionStore.get()?.user.phone,
      });
      const paid = await bundles.payMock(token, created.id);
      setOrder(paid);
      setStep("done");
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        sessionStore.set(null);
        setStep("verify");
        setOtpErr("Your login expired. Verify your phone again.");
      } else if (e instanceof ApiError && e.status === 409) {
        setErr(e.message || "Today's Christmas Bundle slots just filled up.");
      } else setErr(isUnreachable(e) ? "We couldn't reach Doggzi. Try again in a moment." : e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  const ix = steps.indexOf(step);
  const primary: { label: string; dis: boolean; fn: () => void } = {
    address: { label: "Continue →", dis: !addr, fn: next },
    slot: { label: "Continue →", dis: !(date && slot), fn: next },
    accessory: { label: "Continue →", dis: !accessory, fn: next },
    verify: otpSent ? { label: busy ? "Checking…" : "Verify →", dis: otp.length !== 6 || busy, fn: verify } : { label: busy ? "Sending…" : "Send code", dis: !/^[6-9]\d{9}$/.test(digits) || busy, fn: sendOtp },
    review: { label: busy ? "Paying…" : `Pay ${inrPaise(payable)} (test)`, dis: busy, fn: request },
    done: { label: "Close", dis: false, fn: close },
  }[step];
  const selDate = dates.find((d) => d.k === date);

  return (
    <div ref={overlayRef} className={s.overlay} onClick={(e) => { if (e.target === e.currentTarget) close(); }}>
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-label="Christmas Bundle"
        className={s.dialog}
        onKeyDown={(e) => {
          if (e.key === "Escape") { e.preventDefault(); close(); }
          else if (e.key === "Tab") {
            const foc = [...dialogRef.current!.querySelectorAll<HTMLElement>("button:not(:disabled), input, a[href]")];
            const i = foc.indexOf(document.activeElement as HTMLElement);
            if (e.shiftKey && i <= 0) { e.preventDefault(); foc[foc.length - 1]?.focus(); }
            else if (!e.shiftKey && i === foc.length - 1) { e.preventDefault(); foc[0]?.focus(); }
          }
        }}
      >
        <button type="button" ref={closeRef} className={s.close} onClick={close} aria-label="Close">×</button>
        <span className={s.kicker2}>Christmas Bundle</span>

        {phase === "reveal" && (
          <>
            <div className={s.boxWrap}>
              <svg viewBox="0 0 160 150" aria-hidden="true" style={{ width: "100%", display: "block", overflow: "visible" }} stroke="var(--dz-ink)" strokeWidth={3} strokeLinejoin="round" strokeLinecap="round">
                <g ref={sparkleRef} style={{ transformBox: "fill-box", transformOrigin: "80px 10px" }}>
                  <path d="M30 26l10 10M130 26l-10 10M16 70h14M144 70h-14" fill="none" />
                  <path d="M52 8c1 5 3 7 8 8-5 1-7 3-8 8-1-5-3-7-8-8 5-1 7-3 8-8z" fill="var(--dz-pink)" strokeWidth={2} />
                  <path d="M112 4c1 6 3 8 9 9-6 1-8 3-9 9-1-6-3-8-9-9 6-1 8-3 9-9z" fill="var(--dz-paper)" strokeWidth={2} />
                </g>
                <g ref={boxRef} style={{ transformBox: "fill-box", transformOrigin: "80px 142px" }}>
                  <rect x="22" y="62" width="116" height="80" rx="6" fill="var(--dz-orange)" />
                  <rect x="71" y="62" width="18" height="80" fill="var(--dz-pink)" />
                  <path d="M30 76v52" stroke="var(--dz-paper)" strokeWidth={3} opacity={0.6} fill="none" />
                  <g ref={lidRef} style={{ transformBox: "fill-box", transformOrigin: "22px 64px" }}>
                    <rect x="14" y="40" width="132" height="24" rx="6" fill="var(--dz-orange)" />
                    <rect x="71" y="40" width="18" height="24" fill="var(--dz-pink)" />
                    <path d="M80 40c-8-18-34-20-30-4 3 10 22 8 30 4z" fill="var(--dz-pink)" />
                    <path d="M80 40c8-18 34-20 30-4-3 10-22 8-30 4z" fill="var(--dz-pink)" />
                    <circle cx="80" cy="40" r="6" fill="var(--dz-pink)" />
                  </g>
                </g>
              </svg>
            </div>

            <div className={s.grid}>
              {bundle.items.map((it, i) => (
                <div key={it.id} ref={(el) => { itemRefs.current[i] = el; }} className={s.item} style={{ background: it.vertical === "fresh_food" ? "var(--dz-cream)" : it.vertical === "grooming" ? "var(--dz-green-100)" : "var(--dz-pink-200)" }}>
                  <ItemIcon vertical={it.vertical} />
                  <span className={s.itemLabel}>{it.label}</span>
                  <span className={s.itemSub}>{it.value_paise != null ? `worth ${inrPaise(it.value_paise)}` : `Qty ${it.qty}`}</span>
                </div>
              ))}
            </div>

            <div ref={priceRef} className={s.priceBar}>
              <span className={s.worth}>
                <span className={s.worthLine}>worth <s style={{ fontWeight: 600 }}>{inrPaise(bundle.value_paise)}</s></span>
                <span className={s.worthSub}>One bundle · Delhi NCR</span>
              </span>
              <span className={s.price}>{inrPaise(bundle.price_paise)}</span>
            </div>

            <button type="button" ref={btnRef} className={s.getBtn} disabled={!revealed} onClick={getBundle}>Get the bundle</button>
          </>
        )}

        {phase === "checkout" && (
          <div className={s.checkout}>
            {ix > 0 && step !== "done" && (
              <div className={s.stepHead}>
                <button type="button" className={f.round} onClick={back} aria-label="Back">←</button>
                <h2 className={s.stepTitle}>
                  {{ address: "Where should we come?", slot: "Pick a grooming slot", accessory: "Pick an accessory", verify: "Verify your phone", review: "Review & pay", done: "" }[step]}
                </h2>
              </div>
            )}

            {step === "address" && (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.875rem" }}>
                {addrs.map((a, i) => (
                  <button key={i} type="button" className={f.addr} aria-pressed={addr === a} onClick={() => setAddr(a)}>{addrText(a)}</button>
                ))}
                <form onSubmit={saveAddr} noValidate className={f.addrForm}>
                  <span style={{ fontWeight: 600 }}>{addrs.length ? "Or add a new address" : "Add your address"}</span>
                  <UseMyLocationButton onFound={(r) => {
                    setAf((prev) => ({ ...prev, pin: r.pincode || prev.pin, area: r.area || prev.area }));
                    setCoords({ lat: r.lat, lng: r.lng });
                    setAfErr(r.pincode && !r.serviceable ? r.serviceableMessage || "We don't come to this pincode yet." : null);
                  }} />
                  <label className={f.fl}>House / flat<input className={f.in} value={af.line1} autoComplete="address-line1" onChange={(e) => { setAf({ ...af, line1: e.target.value }); setAfErr(null); }} /></label>
                  <label className={f.fl}>Area / sector<input className={f.in} value={af.area} autoComplete="address-line2" onChange={(e) => { setAf({ ...af, area: e.target.value }); setAfErr(null); }} /></label>
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.625rem" }}>
                    <label className={f.fl}>Pincode<input className={f.in} value={af.pin} inputMode="numeric" maxLength={6} autoComplete="postal-code" onChange={(e) => { setAf({ ...af, pin: e.target.value.replace(/\D/g, "").slice(0, 6) }); setAfErr(null); }} /></label>
                    <label className={f.fl}>Landmark (optional)<input className={f.in} value={af.landmark} onChange={(e) => { setAf({ ...af, landmark: e.target.value }); setAfErr(null); }} /></label>
                  </div>
                  {afErr && <p role="alert" className={f.err}>{afErr}</p>}
                  <button type="submit" className={f.primary} style={{ height: "3rem", fontSize: "0.9375rem", boxShadow: "none" }}>Use this address</button>
                </form>
              </div>
            )}

            {step === "slot" && (
              <div style={{ display: "flex", flexDirection: "column", gap: "1.125rem" }}>
                <div role="group" aria-label="Date" className={f.dates}>
                  {dates.map((d) => (
                    <button key={d.k} type="button" className={f.date} aria-pressed={date === d.k} onClick={() => { setDate(d.k); setSlot(null); }}>
                      <span style={{ fontSize: "0.75rem", fontWeight: 500, textTransform: "uppercase" }}>{d.wd}</span>
                      <span style={{ fontFamily: "var(--font-accent)", fontWeight: 700, fontSize: "1.5rem", lineHeight: 1 }}>{d.day}</span>
                      <span style={{ fontSize: "0.75rem", fontWeight: 500 }}>{d.mon}</span>
                    </button>
                  ))}
                </div>
                {!date && <p className={f.hint} style={{ margin: 0 }}>Pick a date to see times.</p>}
                {date && slots.data && (
                  <div role="group" aria-label="Time" className={f.times}>
                    {slots.data.map((t) => (
                      <button key={t.id} type="button" className={f.time} disabled={!t.available} aria-pressed={slot?.id === t.id} onClick={() => setSlot({ id: t.id, label: t.label })}>{t.label}</button>
                    ))}
                  </div>
                )}
                <p className={f.hint} style={{ margin: 0 }}>Times in IST. Greyed-out slots are full.</p>
              </div>
            )}

            {step === "accessory" && (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.625rem" }}>
                {accessoryItems.map((it) => (
                  <button key={it.id} type="button" className={s.accOpt} aria-pressed={accessory?.id === it.id} onClick={() => setAccessory(it)}>
                    <span style={{ flex: 1 }}>{it.label}</span>
                    {it.value_paise != null && <span style={{ fontWeight: 700 }}>worth {inrPaise(it.value_paise)}</span>}
                  </button>
                ))}
              </div>
            )}

            {step === "verify" && (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.875rem" }}>
                <p style={{ margin: 0, fontSize: "0.9375rem", lineHeight: 1.5 }}>We'll text a 6-digit code to confirm it's you. {possessive(pet.name)} bundle is saved to your number.</p>
                <label className={f.fl}>Mobile number
                  <span className={f.phone}><span aria-hidden="true" style={{ padding: "0 0.25rem 0 1rem", fontWeight: 600 }}>+91</span>
                    <input type="tel" inputMode="numeric" maxLength={11} value={phone} autoComplete="tel-national" placeholder="98765 43210" onChange={(e) => { setPhone(e.target.value.replace(/[^\d ]/g, "")); setOtpErr(null); setOtpSent(false); }} />
                  </span>
                </label>
                {otpSent && (
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.625rem" }}>
                    {devCode && <p role="status" className={f.dev}>Dev only: console OTP provider sent <strong style={{ fontFamily: "var(--font-accent)", letterSpacing: ".2em" }}>{devCode}</strong></p>}
                    <label className={f.fl}>6-digit code
                      <input className={f.otp} inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={otp} onChange={(e) => { setOtp(e.target.value.replace(/\D/g, "").slice(0, 6)); setOtpErr(null); }} />
                    </label>
                  </div>
                )}
                {otpErr && <p role="alert" className={f.err}>{otpErr}</p>}
              </div>
            )}

            {step === "review" && (
              <>
                <dl className={s.sum}>
                  {[
                    ["Pet", `${pet.name} · ${pet.breed}`],
                    ["Grooming slot (IST)", selDate && slot ? `${selDate.wd} ${selDate.day} ${selDate.mon}, ${slot.label}` : "—"],
                    ["Accessory", accessory?.label || accessoryItems[0]?.label || "—"],
                    ["Address", addr ? addrText(addr) : "—"],
                    ["Phone", sessionStore.get()?.user.phone || "—"],
                  ].map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
                </dl>
                <CouponField scope="bundle" subtotalPaise={bundle.price_paise} token={sessionStore.get()?.token ?? null} applied={coupon} onApplied={setCoupon} />
                <p style={{ margin: 0, fontSize: "0.9375rem", fontWeight: 600 }}>Payable: {inrPaise(payable)}{coupon && <span style={{ fontWeight: 500, color: "var(--ink-75)" }}> (was {inrPaise(bundle.price_paise)})</span>}</p>
                {err && <p role="alert" className={f.err}>{err}</p>}
                <p style={{ margin: 0, fontSize: "0.8125rem", lineHeight: 1.5, color: "var(--ink-75)" }}>Razorpay (test): no real payment is taken. The total is recomputed on the server.</p>
              </>
            )}

            {step === "done" && order && (
              <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "1rem", textAlign: "center" }}>
                <p style={{ margin: 0, fontSize: "1.125rem", fontWeight: 600 }}>{possessive(pet.name)} Christmas Bundle is confirmed 🎄</p>
                <p style={{ margin: 0, fontSize: "0.9375rem" }}>Paid {inrPaise(order.total_paise)}</p>
                <ul className={s.legs}>
                  {order.sub_orders.map((so) => (
                    <li key={so.id} className={s.leg}>
                      <span>{LEG_LABEL[so.vertical]}</span>
                      <span className={s.legNote}>{LEG_STATUS[so.status] || so.status}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {step !== "done" && (
              <div className={s.foot}>
                <button type="button" className={f.primary} disabled={primary.dis} style={{ background: step === "review" ? "var(--dz-green)" : undefined }} onClick={() => !primary.dis && primary.fn()}>{primary.label}</button>
              </div>
            )}
            {step === "done" && (
              <div className={s.foot}>
                <button type="button" className={f.primary} onClick={close}>Close</button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
