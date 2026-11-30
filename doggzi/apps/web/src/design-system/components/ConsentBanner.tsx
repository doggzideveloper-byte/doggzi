import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { choose, onOpenSettings, stored } from "@/lib/consent";
import { isReduced } from "@/lib/reducedMotion";
import { Button } from "./Button";
import s from "./ConsentBanner.module.css";

/** First-visit cookie banner + Preferences (lazy-loaded after first paint; see lib/consent.ts).
"Accept all" and "Reject non-essential" carry equal weight; "Cookie settings" in the footer reopens Preferences. */
export default function ConsentBanner() {
  const [banner, setBanner] = useState(() => !stored());
  const [prefs, setPrefs] = useState(false);
  useEffect(() => onOpenSettings(() => setPrefs(true)), []);
  const done = (a: boolean, m: boolean) => { choose(a, m); setBanner(false); setPrefs(false); };
  return (
    <>
      {banner && !prefs && <Banner onAccept={() => done(true, true)} onReject={() => done(false, false)} onPrefs={() => setPrefs(true)} />}
      {prefs && <Prefs onSave={done} onClose={() => setPrefs(false)} />}
    </>
  );
}

const slideUp = (el: HTMLElement | null) => {
  if (el && !isReduced()) el.animate([{ transform: "translateY(16px)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 250, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
};

function Banner({ onAccept, onReject, onPrefs }: { onAccept: () => void; onReject: () => void; onPrefs: () => void }) {
  const ref = useRef<HTMLElement>(null);
  useEffect(() => slideUp(ref.current), []);
  return (
    <section ref={ref} className={s.banner} role="region" aria-labelledby="ck-t">
      <div className={s.text}>
        <h2 id="ck-t" className={s.title}>Cookies, your choice</h2>
        <p>We use necessary cookies to run the site. With your permission we'd also use analytics and marketing cookies to improve Doggzi and show you relevant ads. You can change this any time in Cookie settings. <Link to="/privacy" className={s.link}>Privacy Policy</Link></p>
      </div>
      <div className={s.actions}>
        <Button size="sm" variant="secondary" onClick={onAccept}>Accept all</Button>
        <Button size="sm" variant="secondary" onClick={onReject}>Reject non-essential</Button>
        <Button size="sm" variant="ghost" onClick={onPrefs}>Preferences</Button>
      </div>
    </section>
  );
}

const CATS: { key: "necessary" | "analytics" | "marketing"; title: string; body: string }[] = [
  { key: "necessary", title: "Necessary", body: "Keep the site working: your pet passport and cart on this device, sign-in, security, and an anonymous count of people on the site (no cookie, nothing that identifies you)." },
  { key: "analytics", title: "Analytics", body: "Google Analytics 4 helps us see which pages work, so we can make Doggzi better." },
  { key: "marketing", title: "Marketing", body: "Meta Pixel and Google Ads measure our ads and show you relevant ones on other sites." },
];

function Prefs({ onSave, onClose }: { onSave: (a: boolean, m: boolean) => void; onClose: () => void }) {
  const cur = stored();
  const [on, setOn] = useState({ analytics: cur?.analytics ?? false, marketing: cur?.marketing ?? false });
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    slideUp(ref.current);
    ref.current?.querySelector<HTMLElement>("input:not(:disabled)")?.focus();
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key !== "Tab" || !ref.current) return;
      const els = [...ref.current.querySelectorAll<HTMLElement>("a[href],button,input:not(:disabled)")];
      const [first, last] = [els[0], els[els.length - 1]];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    };
    window.addEventListener("keydown", key);
    return () => { window.removeEventListener("keydown", key); prev?.focus?.(); };
  }, [onClose]);
  return (
    <div className={s.overlay} onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div ref={ref} role="dialog" aria-modal="true" aria-labelledby="ckp-t" className={s.dialog}>
        <div className={s.head}>
          <h2 id="ckp-t" className={s.title}>Cookie preferences</h2>
          <button type="button" className={s.close} aria-label="Close" onClick={onClose}>×</button>
        </div>
        <p className={s.intro}>Choose what Doggzi may use. Your choice is kept for 6 months. <Link to="/privacy" className={s.link} onClick={onClose}>Privacy Policy</Link></p>
        <ul className={s.cats}>
          {CATS.map((c) => {
            const fixed = c.key === "necessary";
            return (
              <li key={c.key} className={s.cat}>
                <label className={s.catHead}>
                  <span>{c.title}{fixed && <span className={s.always}>Always on</span>}</span>
                  <input type="checkbox" role="switch" className={s.switch} disabled={fixed} aria-describedby={`ck-${c.key}`}
                    checked={fixed || on[c.key as "analytics" | "marketing"]} onChange={(e) => !fixed && setOn({ ...on, [c.key]: e.target.checked })} />
                </label>
                <p id={`ck-${c.key}`}>{c.body}</p>
              </li>
            );
          })}
        </ul>
        <div className={s.actions}>
          <Button size="sm" variant="secondary" onClick={() => onSave(false, false)}>Reject non-essential</Button>
          <Button size="sm" variant="secondary" onClick={() => onSave(true, true)}>Accept all</Button>
          <Button size="sm" variant="green" onClick={() => onSave(on.analytics, on.marketing)}>Save choices</Button>
        </div>
      </div>
    </div>
  );
}
