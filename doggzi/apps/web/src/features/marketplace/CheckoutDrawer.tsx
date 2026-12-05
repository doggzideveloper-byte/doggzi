import { useEffect, useRef, useState, type PointerEvent } from "react";
import { Link } from "react-router-dom";
import { DELIVERY_ESTIMATE } from "@/content/marketplace";
import { ConsentNote, CouponField, UseMyLocationButton, type AppliedCoupon } from "@/design-system/components";
import { AddressMap } from "@/design-system/components/AddressMap";
import { css } from "@/design-system/motion";
import { track } from "@/lib/analytics";
import { addrText, cityFor } from "@/lib/address";
import { addresses as savedAddresses } from "@/lib/api/addresses";
import { ApiError, isUnreachable } from "@/lib/api/client";
import { showDrafts } from "@/lib/env";
import { auth } from "@/lib/api/auth";
import { geo } from "@/lib/api/geo";
import { market, type MAddress, type MListing, type MOrder, type MVendor } from "@/lib/api/market";
import { inrPaise, possessive } from "@/lib/format";
import type { Passport } from "@/lib/passport";
import { isReduced } from "@/lib/reducedMotion";
import { openRazorpayCheckout } from "@/lib/razorpay";
import { addressesStore, guestStore, sessionStore, useSession } from "@/lib/session";
import { cartId, demoOrders, distanceKm, type CartLine } from "./data";
import s from "./mk.module.css";

const STEPS = ["cart", "address", "contact", "pay", "done"] as const;
type Step = (typeof STEPS)[number];
const TITLES: Record<Step, string> = { cart: "Your cart", address: "Deliver to", contact: "Your details", pay: "Review & pay", done: "Order placed" };
export const TRACK = ["Placed", "Accepted", "Packed", "Out for delivery", "Delivered"];
const TRACK_STATUS = ["placed", "accepted", "packed", "out_for_delivery", "delivered"];
const jwtLive = (t: string) => {
  try { return JSON.parse(atob(t.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).exp * 1000 > Date.now() + 60_000; } catch { return false; }
};

interface Group { vendor: MVendor; lines: { item: MListing; qty: number }[]; sub: number; fee: number }
interface Props {
  narrow: boolean;
  lines: CartLine[];
  byId: Map<string, MListing>;
  pet: Passport;
  isDemo: boolean;
  offline: boolean;
  setQty: (id: string, qty: number) => void;
  onPaid: () => void;
  onClose: () => void;
}

/** Cart grouped by store → address (serviceability per store) → OTP → pay (mock until Razorpay keys) → PACKED WITH LOVE. */
export function CheckoutDrawer({ narrow, lines, byId, pet, isDemo, offline, setQty, onPaid, onClose }: Props) {
  const session = useSession();
  const loggedIn = !!session && jwtLive(session.token);
  const local = offline || isDemo;
  const [step, setStep] = useState<Step>("cart");
  const [addrs, setAddrs] = useState<MAddress[]>(() => addressesStore.get().map((a) => ({ ...a, city: a.city || cityFor(a.pincode) })));
  const [addr, setAddr] = useState<MAddress | null>(null);
  const [af, setAf] = useState({ line1: "", area: "", pin: "" });
  const [afErr, setAfErr] = useState<string | null>(null);
  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [coupon, setCoupon] = useState<AppliedCoupon | null>(null);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [contactErr, setContactErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [payErr, setPayErr] = useState<string | null>(null);
  const [order, setOrder] = useState<MOrder | null>(null);
  const panel = useRef<HTMLDivElement>(null);
  const backdrop = useRef<HTMLDivElement>(null);
  const totalEl = useRef<HTMLSpanElement>(null);
  const shown = useRef<number | null>(null);
  const stamp = useRef<HTMLDivElement>(null);
  const swipe = useRef<{ id: string; x: number; el: HTMLElement } | null>(null);

  const groups: Group[] = [];
  lines.forEach((l) => {
    const item = byId.get(l.listing_id);
    if (!item) return;
    let g = groups.find((x) => x.vendor.id === item.vendor.id);
    if (!g) groups.push((g = { vendor: item.vendor, lines: [], sub: 0, fee: item.vendor.delivery_fee_paise }));
    g.lines.push({ item, qty: l.qty });
    g.sub += item.price_paise * l.qty;
  });
  const total = groups.reduce((t, g) => t + g.sub + g.fee, 0);
  const payable = Math.max(0, total - (coupon?.discountPaise || 0));
  const count = lines.reduce((t, l) => t + l.qty, 0);
  const blocked = addr ? groups.filter((g) => !g.vendor.serviceable_pincodes.includes(addr.pincode)) : [];

  // Logged-in customers see their saved addresses from every device; guests keep the device-local list.
  useEffect(() => {
    if (!loggedIn) return;
    savedAddresses.mine(session!.token).then((rows) => {
      setAddrs((prev) => {
        const fromServer: MAddress[] = rows.map((r) => ({ line1: r.line1, line2: r.line2 || undefined, landmark: r.landmark || undefined, city: r.city, pincode: r.pincode, lat: r.lat ?? undefined, lng: r.lng ?? undefined }));
        const extra = prev.filter((p) => !fromServer.some((f) => f.line1 === p.line1 && f.pincode === p.pincode));
        return [...fromServer, ...extra];
      });
    }).catch(() => { /* saved addresses are a convenience; a failed fetch just falls back to the local list */ });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loggedIn]);

  useEffect(() => {
    panel.current?.querySelector<HTMLElement>("[data-close]")?.focus({ preventScroll: true });
    if (isReduced()) return;
    panel.current?.animate([{ transform: narrow ? "translateY(100%)" : "translateX(100%)" }, { transform: "none" }], { duration: 450, easing: css.easeOut });
    backdrop.current?.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 350, easing: css.easeOut });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const close = () => {
    const p = panel.current;
    if (!p || isReduced()) return onClose();
    p.animate([{ transform: "none" }, { transform: narrow ? "translateY(100%)" : "translateX(100%)" }], { duration: 300, easing: css.easeOut, fill: "forwards" }).onfinish = onClose;
  };

  // Grand total counts up (en-IN).
  useEffect(() => {
    const el = totalEl.current;
    if (!el) return void (shown.current = null);
    if (shown.current == null || isReduced()) {
      shown.current = payable;
      el.textContent = inrPaise(payable);
      return;
    }
    const from = shown.current, t0 = performance.now();
    let raf = 0;
    const tick = (now: number) => {
      const t = Math.min(1, (now - t0) / 600), v = Math.round(from + (payable - from) * (1 - Math.pow(1 - t, 3)));
      el.textContent = inrPaise(v);
      shown.current = v;
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [payable, step]);

  useEffect(() => {
    if (step === "done" && stamp.current && !isReduced())
      stamp.current.animate([{ transform: "scale(1.7) rotate(-18deg)", opacity: 0 }, { transform: "scale(1) rotate(-6deg)", opacity: 1 }], { duration: 480, easing: css.bouncy });
  }, [step]);

  const skipContact = loggedIn;
  const next = () => {
    let nx = STEPS[STEPS.indexOf(step) + 1];
    if (nx === "contact" && skipContact) nx = "pay";
    setStep(nx);
  };
  const back = () => {
    let pv = STEPS[STEPS.indexOf(step) - 1];
    if (pv === "contact" && skipContact) pv = "address";
    if (pv) setStep(pv);
  };

  const checkPin = async (pin: string) => {
    if (!/^\d{6}$/.test(pin)) return;
    try {
      const r = await geo.serviceable(pin);
      if (!r.serviceable) setAfErr(r.message || "We don’t deliver to this pincode yet.");
    } catch {
      // Advisory only: the order's own per-vendor pincode check still applies at the next step.
    }
  };

  const saveAddr = (e: React.FormEvent) => {
    e.preventDefault();
    if (!af.line1.trim() || !af.area.trim()) return setAfErr("Add your house/flat and area.");
    if (!/^\d{6}$/.test(af.pin)) return setAfErr("Enter a 6-digit pincode.");
    const a: MAddress = { line1: af.line1.trim(), line2: af.area.trim(), city: cityFor(af.pin), pincode: af.pin, lat: coords?.lat, lng: coords?.lng };
    const list = [...addrs, a];
    addressesStore.set(list);
    setAddrs(list);
    setAddr(a);
    setAf({ line1: "", area: "", pin: "" });
    if (loggedIn) savedAddresses.add(session!.token, { ...a, is_default: addrs.length === 0 }).catch(() => { /* best-effort sync */ });
  };

  const digits = phone.replace(/\D/g, "");
  /** No OTP: a guest identity good for one checkout. "Change number" is just calling this again. */
  const submitContact = async () => {
    setContactErr(null);
    if (!name.trim()) return setContactErr("Add your name.");
    if (!/^[6-9]\d{9}$/.test(digits)) return setContactErr("Enter a valid 10-digit mobile number.");
    if (local) {
      guestStore.set({ token: "demo-guest", guest: { id: "demo", name: name.trim(), phone: `+91${digits}`, email: email.trim() || null } });
      return setStep("pay");
    }
    setBusy(true);
    try {
      const r = await auth.guestToken(name.trim(), `+91${digits}`, email.trim() || undefined,
        { source: "marketplace", cartValuePaise: total, pincode: addr?.pincode, step: "contact" });
      guestStore.set({ token: r.access_token, guest: r.guest });
      setStep("pay");
    } catch (e) {
      setContactErr(e instanceof Error ? e.message : "Couldn't save your details. Try again.");
    } finally {
      setBusy(false);
    }
  };

  const pay = async () => {
    setPayErr(null);
    setBusy(true);
    if (local) {
      await new Promise((r) => setTimeout(r, isReduced() ? 0 : 900));
      const id = crypto.randomUUID?.() || String(Date.now());
      const o: MOrder = {
        id, status: "paid", total_paise: total, discount_paise: 0, coupon_code: null, address: addr as unknown as Record<string, string>, created_at: new Date().toISOString(), lines: [],
        is_guest: true, phone_verified: true,
        sub_orders: groups.map((g) => ({ id: `${id}-${g.vendor.id}`, vendor: g.vendor, subtotal_paise: g.sub, delivery_fee_paise: g.fee, status: "placed", sla_due_at: null, items: g.lines.map((l) => ({ sku: l.item.sku, name: l.item.name, qty: l.qty, price_paise_at_order: l.item.price_paise })) })),
      };
      demoOrders.set((l) => [...l, o]);
      track("market_order_paid", { stores: groups.length, demo: true });
      setOrder(o);
      guestStore.set(null);
      setBusy(false);
      onPaid();
      return setStep("done");
    }
    const guestInfo = guestStore.get();
    const token = sessionStore.get()?.token || guestInfo?.token;
    if (!token) { setBusy(false); setPayErr("Something went wrong. Please start again."); return setStep("contact"); }
    try {
      const created = await market.createOrder(token, {
        address: addr!, lines: lines.map((l) => ({ listing_id: l.listing_id, qty: l.qty })), coupon_code: coupon?.code, client_total_paise: total,
        pet: { name: pet.name, type: pet.type, breed: pet.breed || null },
        ...(guestInfo ? { customer_name: guestInfo.guest.name, customer_email: guestInfo.guest.email || undefined } : {}),
      });
      if (created.payment.mode === "mock") {
        const paid = await market.payMock(token, created.order.id, cartId());
        track("market_order_paid", { stores: paid.sub_orders.length, order_id: paid.id });
        setOrder(paid);
        guestStore.set(null);
        onPaid();
        setStep("done");
        return;
      }
      const contactPhone = sessionStore.get()?.user.phone || guestInfo?.guest.phone;
      await openRazorpayCheckout({
        keyId: created.payment.razorpay_key_id!,
        razorpayOrderId: created.payment.razorpay_order_id!,
        amountPaise: created.payment.amount_paise,
        description: `Doggzi Marketplace · ${groups.map((g) => g.vendor.name).join(", ")}`,
        prefill: { contact: contactPhone, name: guestInfo?.guest.name, email: guestInfo?.guest.email || undefined },
        onSuccess: async (razorpay_payment_id, razorpay_signature) => {
          setPayErr(null);
          setBusy(true);
          try {
            const paid = await market.payVerify(token, created.order.id, cartId(), { razorpay_payment_id, razorpay_signature });
            track("market_order_paid", { stores: paid.sub_orders.length, order_id: paid.id });
            setOrder(paid);
            guestStore.set(null);
            onPaid();
            setStep("done");
          } catch (e) {
            setPayErr(e instanceof Error ? e.message : "We couldn't confirm your payment. Contact us before trying again.");
          } finally {
            setBusy(false);
          }
        },
        onDismiss: () => { setBusy(false); setPayErr("Payment cancelled. Your items are still reserved for a few minutes."); },
      });
      return;
    } catch (e) {
      const d = e instanceof ApiError ? (e.detail as { code?: string; message?: string }) : null;
      if (e instanceof ApiError && e.status === 401) {
        sessionStore.set(null);
        guestStore.set(null);
        setStep("contact");
        setContactErr("Your session expired. Enter your details again.");
      } else if (d?.code === "not_serviceable") {
        setStep("address");
        setPayErr(d.message || "A store can't deliver there.");
      } else if (d?.code === "out_of_stock") setPayErr(`${d.message}. Update your cart and try again.`);
      else setPayErr(isUnreachable(e) ? "We couldn't reach Doggzi. Try again in a moment." : (d?.message || (e instanceof Error ? e.message : "Something went wrong.")));
    } finally {
      setBusy(false);
    }
  };

  const ix = STEPS.indexOf(step);
  const primary = {
    cart: { label: "Checkout →", dis: !count, fn: next },
    address: { label: "Continue →", dis: !addr || blocked.length > 0 || !count, fn: next },
    contact: { label: busy ? "Saving…" : "Continue →", dis: busy, fn: submitContact },
    pay: { label: busy ? "Confirming payment…" : `Pay ${inrPaise(payable)}`, dis: busy || !count, fn: pay },
    done: { label: "Keep shopping", dis: false, fn: close },
  }[step];

  const onDown = (id: string) => (e: PointerEvent<HTMLLIElement>) => { if (!(e.target as Element).closest("button")) swipe.current = { id, x: e.clientX, el: e.currentTarget }; };
  const onMove = (id: string) => (e: PointerEvent<HTMLLIElement>) => {
    const sw = swipe.current;
    if (!sw || sw.id !== id) return;
    const dx = Math.min(0, e.clientX - sw.x);
    sw.el.style.transform = `translateX(${dx}px)`;
    sw.el.style.opacity = String(1 + dx / 240);
  };
  const onUp = (id: string) => (e: PointerEvent<HTMLLIElement>) => {
    const sw = swipe.current;
    if (!sw || sw.id !== id) return;
    swipe.current = null;
    sw.el.style.transform = "";
    sw.el.style.opacity = "";
    if (e.clientX - sw.x < -90) setQty(id, 0);
  };

  return (
    <div className={`${s.drawerRoot} ${narrow ? s.narrow : ""}`}>
      <div ref={backdrop} className={s.backdrop} onClick={close} aria-hidden="true" />
      <div ref={panel} role="dialog" aria-modal="true" aria-labelledby="ck-title" className={s.panel}
        onKeyDown={(e) => {
          if (e.key === "Escape") { e.preventDefault(); close(); }
          else if (e.key === "Tab") {
            const f = [...panel.current!.querySelectorAll<HTMLElement>("button:not(:disabled), input, a[href]")];
            const i = f.indexOf(document.activeElement as HTMLElement);
            if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1]?.focus(); }
            else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0]?.focus(); }
          }
        }}>
        <div className={s.pHead}>
          {ix > 0 && step !== "done" && !busy && <button type="button" className={s.round} style={{ fontSize: "1.125rem", fontWeight: 600 }} onClick={back} aria-label="Back">←</button>}
          <div style={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column", gap: "0.125rem" }}>
            <span className={s.kicker}>{step === "done" ? "Thank you" : `Step ${ix + 1} of 4`}</span>
            <h2 id="ck-title" className={s.pTitle}>{TITLES[step]}</h2>
          </div>
          <button type="button" data-close="" className={s.round} onClick={close} aria-label="Close cart">×</button>
        </div>
        <div className={s.progress} aria-hidden="true">{[0, 1, 2, 3].map((k) => <span key={k} data-on={k <= ix} />)}</div>

        <div className={s.body}>
          {local && step !== "done" && <p className={s.demo}>{isDemo ? "Demo pet: nothing is sent to Doggzi." : "Demo mode: the marketplace service isn't reachable, so this stays on this device."}</p>}

          {step === "cart" && (
            <>
              {!count && (
                <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "0.875rem", padding: "2rem 0.5rem", textAlign: "center" }}>
                  <p style={{ margin: 0, fontSize: "1.0625rem", fontWeight: 600 }}>Your cart is empty.</p>
                  <a href="#shop" onClick={close} style={{ fontWeight: 600 }}>Start shopping</a>
                </div>
              )}
              <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                {groups.map((g) => {
                  const d = distanceKm(g.vendor);
                  return (
                    <div key={g.vendor.id} className={s.group}>
                      <div className={s.groupHead}>
                        <span style={{ fontFamily: "var(--font-accent)", fontWeight: 700, fontSize: "1rem", letterSpacing: ".06em", textTransform: "uppercase" }}>{g.vendor.name}</span>
                        <span style={{ fontSize: "0.8125rem", fontWeight: 500 }}>{d != null ? `${d} km away` : g.vendor.area}</span>
                      </div>
                      <ul style={{ margin: 0, padding: "0.625rem", listStyle: "none", display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                        {g.lines.map(({ item, qty }) => (
                          <li key={item.id} className={s.line} onPointerDown={onDown(item.id)} onPointerMove={onMove(item.id)} onPointerUp={onUp(item.id)} onPointerCancel={onUp(item.id)}>
                            <span style={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column", gap: "0.125rem" }}>
                              <span className={s.cardName} style={{ minHeight: 0 }}>{item.name}</span>
                              <span style={{ fontFamily: "var(--font-accent)", fontWeight: 700, fontSize: "1rem" }}>{inrPaise(item.price_paise * qty)}</span>
                            </span>
                            <span role="group" aria-label={`Quantity of ${item.name}`} className={`${s.stepper} ${s.stepperSm}`}>
                              <button type="button" aria-label={qty === 1 ? `Remove ${item.name}` : `One less ${item.name}`} onClick={() => setQty(item.id, qty - 1)}>−</button>
                              <span style={{ minWidth: "1.25rem", textAlign: "center", fontWeight: 700 }}>{qty}</span>
                              <button type="button" aria-label={`One more ${item.name}`} disabled={qty >= Math.min(10, item.available_qty)} onClick={() => setQty(item.id, qty + 1)}>+</button>
                            </span>
                          </li>
                        ))}
                      </ul>
                      <div className={s.sums}>
                        <span><span>Subtotal</span><strong style={{ fontWeight: 600 }}>{inrPaise(g.sub)}</strong></span>
                        <span><span>Delivery</span><strong style={{ fontWeight: 600 }}>{g.fee ? inrPaise(g.fee) : "Free"}</strong></span>
                      </div>
                    </div>
                  );
                })}
              </div>
              {count > 0 && <p style={{ margin: "0.75rem 0 0", fontSize: "0.8125rem", color: "rgba(20,18,16,.7)" }}>Swipe an item left to remove it.{showDrafts ? " Delivery fee: draft, set per store." : ""}</p>}
            </>
          )}

          {step === "address" && (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.875rem" }}>
              {addrs.map((a, i) => <button key={i} type="button" className={s.addr} aria-pressed={addr === a} onClick={() => { setAddr(a); setPayErr(null); }}>{addrText(a)}</button>)}
              {blocked.map((g) => (
                <div key={g.vendor.id} role="alert" className={s.blocked}>
                  <p style={{ margin: 0, fontSize: "0.9375rem", fontWeight: 600 }}>{g.vendor.name} can't deliver to {addr!.pincode} yet.</p>
                  <button type="button" className={s.fchip} style={{ alignSelf: "flex-start", height: "2.75rem", background: "var(--dz-paper)" }} onClick={() => g.lines.forEach((l) => setQty(l.item.id, 0))}>Remove its items</button>
                </div>
              ))}
              {payErr && <p role="alert" className={s.err}>{payErr}</p>}
              <form onSubmit={saveAddr} noValidate className={s.form}>
                <span style={{ fontWeight: 600 }}>{addrs.length ? "Or add a new address" : "Add your address"}</span>
                <UseMyLocationButton onFound={(r) => {
                  setAf((prev) => ({ ...prev, pin: r.pincode || prev.pin, area: r.area || prev.area }));
                  setCoords({ lat: r.lat, lng: r.lng });
                  setAfErr(r.pincode && !r.serviceable ? r.serviceableMessage || "We don’t come to this pincode yet." : null);
                }} />
                <label className={s.fl}>House / flat<input className={s.in} value={af.line1} autoComplete="address-line1" onChange={(e) => { setAf({ ...af, line1: e.target.value }); setAfErr(null); }} /></label>
                <label className={s.fl}>Area / sector<input className={s.in} value={af.area} autoComplete="address-line2" onChange={(e) => { setAf({ ...af, area: e.target.value }); setAfErr(null); }} /></label>
                <label className={s.fl}>Pincode<input className={s.in} value={af.pin} inputMode="numeric" maxLength={6} autoComplete="postal-code"
                  onChange={(e) => { setAf({ ...af, pin: e.target.value.replace(/\D/g, "").slice(0, 6) }); setAfErr(null); }} onBlur={() => checkPin(af.pin)} /></label>
                {afErr && <p role="alert" className={s.err}>{afErr}</p>}
                <AddressMap lat={coords?.lat ?? null} lng={coords?.lng ?? null} onMove={(lat, lng) => setCoords({ lat, lng })} />
                <p style={{ margin: 0, fontSize: "0.75rem", color: "var(--ink-75)" }}>Drag the pin if it's not quite right.</p>
                <button type="submit" className={s.primary} style={{ height: "3rem", fontSize: "0.9375rem", boxShadow: "none" }}>Use this address</button>
              </form>
            </div>
          )}

          {step === "contact" && (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.875rem" }}>
              <p style={{ margin: 0, fontSize: "0.9375rem", lineHeight: 1.5 }}>No account needed -- just a few details so the store can reach you.</p>
              <label className={s.fl}>Name<input className={s.in} value={name} autoComplete="name" onChange={(e) => { setName(e.target.value); setContactErr(null); }} /></label>
              <label className={s.fl}>Mobile number
                <span className={s.phone}><span aria-hidden="true" style={{ padding: "0 0.25rem 0 1rem", fontWeight: 600 }}>+91</span>
                  <input type="tel" inputMode="numeric" maxLength={11} value={phone} autoComplete="tel-national" placeholder="98765 43210" onChange={(e) => { setPhone(e.target.value.replace(/[^\d ]/g, "")); setContactErr(null); }} />
                </span>
              </label>
              <ConsentNote />
              <label className={s.fl}>Email (optional)<input className={s.in} type="email" value={email} autoComplete="email" onChange={(e) => { setEmail(e.target.value); setContactErr(null); }} /></label>
              {contactErr && <p role="alert" className={s.err}>{contactErr}</p>}
            </div>
          )}

          {step === "pay" && (
            <>
              <dl className={s.sum}>
                {[
                  ["Items", `${count} item${count === 1 ? "" : "s"} from ${groups.map((g) => g.vendor.name).join(", ")}`],
                  ["Deliver to", addr ? addrText(addr) : "—"],
                  ["Estimate", DELIVERY_ESTIMATE],
                ].map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
                <div>
                  <dt>Phone</dt>
                  <dd>{sessionStore.get()?.user.phone || guestStore.get()?.guest.phone || "—"}
                    {!loggedIn && <button type="button" onClick={() => setStep("contact")} style={{ marginLeft: "0.625rem", font: "inherit", fontWeight: 600, textDecoration: "underline", background: "none", border: 0, cursor: "pointer", color: "inherit" }}>Change number</button>}
                  </dd>
                </div>
              </dl>
              {!local && (
                <div style={{ marginTop: "0.875rem" }}>
                  <CouponField scope="marketplace" subtotalPaise={total} token={sessionStore.get()?.token ?? guestStore.get()?.token ?? null} applied={coupon} onApplied={setCoupon} />
                </div>
              )}
              {coupon && <p style={{ margin: "0.625rem 0 0", fontSize: "0.9375rem", fontWeight: 600 }}>Payable: {inrPaise(payable)} <span style={{ fontWeight: 500, color: "var(--ink-75)" }}>(was {inrPaise(total)})</span></p>}
              {busy && <p role="status" className={s.note} style={{ marginTop: "0.875rem", fontSize: "0.875rem", fontWeight: 600 }}>Confirming payment…</p>}
              {payErr && <p role="alert" className={s.err} style={{ marginTop: "0.75rem" }}>{payErr}</p>}
              <p style={{ margin: "0.875rem 0 0", fontSize: "0.8125rem", lineHeight: 1.5, color: "var(--ink-75)" }}>The total is recomputed on the server and your items are reserved before you pay. Payment runs through Razorpay.</p>
            </>
          )}

          {step === "done" && order && (
            <>
              <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "1rem", padding: "1.25rem 0.25rem", textAlign: "center" }}>
                <div ref={stamp} className={s.stamp}>Packed with love</div>
                <p style={{ margin: 0, fontSize: "1.0625rem", fontWeight: 600 }}>{possessive(pet.name)} order is with the store.</p>
                <p style={{ margin: 0, fontSize: "0.9375rem" }}>Total {inrPaise(order.total_paise)}</p>
                {!local && <Link to={`/orders/${order.id}`} onClick={onClose} style={{ fontWeight: 600 }}>Track this order →</Link>}
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                {order.sub_orders.map((so) => <OrderTrack key={so.id} store={so.vendor.name} reference={order.id.slice(0, 6).toUpperCase()} status={so.status} />)}
              </div>
            </>
          )}
        </div>

        <div className={s.foot}>
          {step !== "done" && step !== "contact" && (
            <div style={{ display: "flex", flexDirection: "column", lineHeight: 1.1 }}>
              <span style={{ fontSize: "0.75rem", fontWeight: 500 }}>Total</span>
              <span ref={totalEl} aria-live="polite" style={{ fontFamily: "var(--font-accent)", fontWeight: 700, fontSize: "1.625rem", fontVariantNumeric: "tabular-nums" }} />
            </div>
          )}
          <button type="button" className={s.primary} disabled={primary.dis} style={{ background: step === "pay" ? "var(--dz-pink)" : undefined }} onClick={() => !primary.dis && primary.fn()}>{primary.label}</button>
        </div>
      </div>
    </div>
  );
}

/** Per-store timeline (Placed → Delivered) with the line-art van easing in. Reused by /orders/:id. */
export function OrderTrack({ store, reference, status }: { store: string; reference: string; status: string }) {
  const van = useRef<SVGSVGElement>(null);
  const at = Math.max(0, TRACK_STATUS.indexOf(status));
  useEffect(() => {
    if (van.current && !isReduced()) van.current.animate([{ transform: "translateX(-30px)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 900, delay: 400, easing: css.easeOut, fill: "backwards" });
  }, []);
  return (
    <div className={s.track}>
      <span style={{ fontFamily: "var(--font-accent)", fontWeight: 700, fontSize: "0.9375rem", letterSpacing: ".08em", textTransform: "uppercase" }}>{store} · order {reference}</span>
      <div style={{ position: "relative", height: "2.5rem", margin: "0 0.75rem" }}>
        <span aria-hidden="true" style={{ position: "absolute", left: 0, right: 0, top: "1.875rem", height: "0.15625rem", background: "var(--dz-ink)" }} />
        <svg ref={van} viewBox="0 0 72 46" aria-hidden="true" style={{ position: "absolute", left: `calc(${(at / 4) * 100}% - 14px)`, top: 0, width: "2.75rem", height: "1.75rem" }} fill="var(--dz-paper)" stroke="var(--dz-ink)" strokeWidth="2.4" strokeLinejoin="round">
          <path d="M2 8h44v28H2z" /><path d="M46 14h14l10 12v10H46z" fill="var(--dz-pink)" /><circle cx="16" cy="38" r="6" fill="var(--dz-ink)" /><circle cx="58" cy="38" r="6" fill="var(--dz-ink)" />
        </svg>
      </div>
      <ol className={s.trackSteps}>
        {TRACK.map((l, k) => <li key={l} aria-current={k === at ? "step" : undefined}><span aria-hidden="true" className={s.trackDot} data-on={k <= at} />{l}</li>)}
      </ol>
    </div>
  );
}
