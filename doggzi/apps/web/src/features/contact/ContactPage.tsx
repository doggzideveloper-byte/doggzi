import { useState, type FormEvent } from "react";
import { Button, Header, PassportChip, SiteFooter } from "@/design-system/components";
import { SITE, waLink } from "@/content/site-config";
import { usePet } from "@/lib/passport";
import s from "./ContactPage.module.css";

const PARTNER_TYPES: [string, string][] = [
  ["store", "Store"],
  ["groomer", "Groomer"],
  ["trainer", "Trainer"],
  ["vet", "Vet"],
  ["kitchen", "Kitchen"],
];

export default function ContactPage() {
  const { pet } = usePet();
  const [form, setForm] = useState({ name: "", type: "store", contact: "", message: "" });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const typeLabel = PARTNER_TYPES.find(([k]) => k === form.type)?.[1] ?? form.type;
    const subject = encodeURIComponent(`Partner with Doggzi — ${typeLabel}`);
    const body = encodeURIComponent(`Name: ${form.name}\nType: ${typeLabel}\nContact: ${form.contact}\n\n${form.message}`);
    window.location.href = `mailto:${SITE.grievanceOfficer.email}?subject=${subject}&body=${body}`;
  };

  return (
    <div style={{ minHeight: "100vh" }}>
      <Header right={pet && <PassportChip pet={pet} pop={false} />} />
      <main className={`dz-container ${s.page}`}>
        <div>
          <h1 className={`dz-display ${s.h1}`}>Get in touch</h1>
          <p className={s.intro}>Questions about an order, a booking or your pet's passport — we're here {SITE.supportHours.toLowerCase()}.</p>
        </div>

        <div className={s.grid}>
          <div className={s.card}>
            <h2 className={s.cardTitle}>Contact us</h2>
            <p className={s.row}>Email: <a href={`mailto:${SITE.email}`}>{SITE.email}</a></p>
            <p className={s.row}>Phone: <a href={`tel:${SITE.phone.replace(/\s/g, "")}`}>{SITE.phone}</a></p>
            <p className={s.row}><a href={waLink()} target="_blank" rel="noopener noreferrer">WhatsApp us</a></p>
            <p className={s.row}><a href="https://razorpay.me/@doggzi" target="_blank" rel="noopener noreferrer">Pay Doggzi</a></p>
            <p className={s.row}>Hours: {SITE.supportHours}</p>
          </div>

          <div className={s.card}>
            <h2 className={s.cardTitle}>Visit us</h2>
            <p className={s.row}>{SITE.operatingPremises}</p>
          </div>

          <div className={s.card}>
            <h2 className={s.cardTitle}>Company details</h2>
            <p className={s.row}>{SITE.company} (CIN {SITE.cin})</p>
            <p className={s.row}>Registered office: {SITE.registeredOffice}</p>
            <p className={s.row}>FSSAI Licence No. {SITE.fssai} (State licence, valid till {SITE.fssaiValidTill})</p>
          </div>

          <div className={s.card}>
            <h2 className={s.cardTitle}>Grievance officer</h2>
            <p className={s.row}>{SITE.grievanceOfficer.name}</p>
            <p className={s.row}><a href={`mailto:${SITE.grievanceOfficer.email}`}>{SITE.grievanceOfficer.email}</a></p>
          </div>
        </div>

        <form id="partner" className={s.form} onSubmit={submit}>
          <h2 className={s.formHead}>Partner with us</h2>
          <p className={s.intro}>Run a store, groom, train, treat or cook for pets? Tell us about your business.</p>
          <div className={s.field}>
            <label className={s.label} htmlFor="pw-name">Your name</label>
            <input id="pw-name" className={s.input} required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div className={s.field}>
            <label className={s.label} htmlFor="pw-type">I'm a</label>
            <select id="pw-type" className={s.select} value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
              {PARTNER_TYPES.map(([k, label]) => <option key={k} value={k}>{label}</option>)}
            </select>
          </div>
          <div className={s.field}>
            <label className={s.label} htmlFor="pw-contact">Phone or email</label>
            <input id="pw-contact" className={s.input} required value={form.contact} onChange={(e) => setForm({ ...form, contact: e.target.value })} />
          </div>
          <div className={s.field}>
            <label className={s.label} htmlFor="pw-message">Tell us about your business</label>
            <textarea id="pw-message" className={s.textarea} value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} />
          </div>
          <Button type="submit" variant="primary">Send</Button>
        </form>
      </main>
      <SiteFooter />
    </div>
  );
}
