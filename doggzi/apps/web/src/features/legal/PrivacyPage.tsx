import { Header, PassportChip, SiteFooter } from "@/design-system/components";
import { SITE } from "@/content/site-config";
import { openSettings } from "@/lib/consent";
import { usePet } from "@/lib/passport";
import s from "./legal.module.css";

/** Privacy Policy, structured around India's DPDP Act 2023. */
export default function PrivacyPage() {
  const { pet } = usePet();
  return (
    <div style={{ minHeight: "100vh" }}>
      <Header right={pet && <PassportChip pet={pet} pop={false} />} />
      <main className={`dz-container ${s.page}`}>
        <h1 className={`dz-display ${s.h1}`}>Privacy Policy</h1>
        <p className={s.meta}>Last updated: 1 December 2026. This policy explains how {SITE.company} handles personal data.</p>

        <section className={s.sec}>
          <h2>Who we are</h2>
          <p>{SITE.company} (CIN {SITE.cin}), registered office {SITE.registeredOffice} ("Doggzi", "we") runs this website and the Doggzi app. For the personal data described here we are the Data Fiduciary under the Digital Personal Data Protection Act, 2023.</p>
        </section>

        <section className={s.sec}>
          <h2>What we collect</h2>
          <ul>
            <li><strong>Pet passport:</strong> your pet's name, type and breed. Kept on your device until you sign in.</li>
            <li><strong>Account:</strong> your mobile number, used to send a one-time sign-in code.</li>
            <li><strong>Checkout details:</strong> your name and mobile number as soon as you enter them at checkout, kept even if you don't complete the order or booking, so we can follow up with you about it.</li>
            <li><strong>Bookings and orders:</strong> address, pincode, the services or products you choose, and notes you add.</li>
            <li><strong>Payments:</strong> handled by Razorpay. We don't see or store your card or UPI details.</li>
            <li><strong>Usage:</strong> an anonymous count of people on each page (no cookie, nothing that identifies you) and, only if you allow it, analytics and marketing cookies.</li>
          </ul>
        </section>

        <section className={s.sec}>
          <h2>Why we use it</h2>
          <p>To create your pet's passport, take and deliver bookings and orders, send WhatsApp and SMS updates about them, and keep the service safe. Our legal basis: <strong>necessity</strong> to provide the service for bookings, orders and delivery; <strong>legal obligation</strong> for tax and invoicing records; and, for analytics and marketing cookies, your <strong>consent</strong>, which you can withdraw at any time in Cookie settings.</p>
        </section>

        <section className={s.sec}>
          <h2>Children's data</h2>
          <p>Doggzi is for adults aged 18 and over. We don't have a parental-consent process and don't knowingly collect personal data from children.</p>
        </section>

        <section className={s.sec} id="cookies">
          <h2>Cookies</h2>
          <div className={s.tableWrap}>
            <table className={s.table}>
              <thead><tr><th scope="col">Category</th><th scope="col">What it does</th><th scope="col">Tools</th></tr></thead>
              <tbody>
                <tr><td>Necessary (always on)</td><td>Runs the site: passport and cart on your device, sign-in, security, anonymous visitor count, and your cookie choice (<code>dz_consent</code>, 6 months).</td><td>Doggzi</td></tr>
                <tr><td>Analytics (optional)</td><td>Shows which pages work so we can improve them.</td><td>Google Analytics 4</td></tr>
                <tr><td>Marketing (optional)</td><td>Measures our ads and shows you relevant ones on other sites.</td><td>Meta Pixel, Google Ads</td></tr>
              </tbody>
            </table>
          </div>
          <p>Optional cookies are off until you allow them. You can change your choice or withdraw consent at any time; withdrawing is as easy as giving it.</p>
          <p><button type="button" className={s.btnLink} onClick={openSettings}>Open cookie settings</button></p>
        </section>

        <section className={s.sec}>
          <h2>Who we share it with</h2>
          <p>Only those who help us serve you: the groomer, trainer, vet or store fulfilling your booking or order, Razorpay for payments, Twilio for sending SMS and OTP messages, AWS (Mumbai, India) for hosting, and, if you allow analytics or marketing cookies, Google Analytics and Meta. Your data is stored in India; some of these processors may handle data outside India under their own safeguards.</p>
        </section>

        <section className={s.sec}>
          <h2>How long we keep it</h2>
          <ul>
            <li>Account data: while your account is active, plus 1 year.</li>
            <li>Order and invoice records: 8 years (tax law).</li>
            <li>OTP and session logs: 90 days.</li>
            <li>Analytics data: for as long as the provider's own retention settings keep it.</li>
          </ul>
        </section>

        <section className={s.sec}>
          <h2>Your rights</h2>
          <p>You can ask to access, correct or erase your personal data, withdraw consent, nominate someone to act for you, and raise a grievance. If you are not satisfied with our reply, you can approach the Data Protection Board of India.</p>
        </section>

        <section className={s.sec}>
          <h2>Contact and grievances</h2>
          <p>Grievance Officer: {SITE.grievanceOfficer.name}, {SITE.registeredOffice}. Email <a href={`mailto:${SITE.grievanceOfficer.email}`}>{SITE.grievanceOfficer.email}</a>. We acknowledge grievances within 48 hours and resolve them within 30 days.</p>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
