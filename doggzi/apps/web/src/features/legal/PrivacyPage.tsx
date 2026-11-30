import { Badge, Header, PassportChip, SiteFooter } from "@/design-system/components";
import { SITE } from "@/content/site-config";
import { openSettings } from "@/lib/consent";
import { usePet } from "@/lib/passport";
import s from "./legal.module.css";

/** Privacy Policy. DRAFT placeholder text, structured around India's DPDP Act 2023: to be replaced with the final,
legally reviewed policy before launch. Square-bracketed items are deliberately unfilled. */
export default function PrivacyPage() {
  const { pet } = usePet();
  return (
    <div style={{ minHeight: "100vh" }}>
      <Header right={pet && <PassportChip pet={pet} pop={false} />} />
      <main className={`dz-container ${s.page}`}>
        <Badge tone="draft">Draft · placeholder text, not yet reviewed</Badge>
        <h1 className={`dz-display ${s.h1}`}>Privacy Policy</h1>
        <p className={s.meta}>Last updated: [date]. This draft explains how {SITE.company} handles personal data. The final policy will replace it before launch.</p>

        <section className={s.sec}>
          <h2>Who we are</h2>
          <p>{SITE.company} ("Doggzi", "we") runs this website and the Doggzi app. For the personal data described here we are the Data Fiduciary under the Digital Personal Data Protection Act, 2023.</p>
        </section>

        <section className={s.sec}>
          <h2>What we collect</h2>
          <ul>
            <li><strong>Pet passport:</strong> your pet's name, type and breed. Kept on your device until you sign in.</li>
            <li><strong>Account:</strong> your mobile number, used to send a one-time sign-in code.</li>
            <li><strong>Bookings and orders:</strong> address, pincode, the services or products you choose, and notes you add.</li>
            <li><strong>Payments:</strong> handled by Razorpay. We don't see or store your card or UPI details.</li>
            <li><strong>Usage:</strong> an anonymous count of people on each page (no cookie, nothing that identifies you) and, only if you allow it, analytics and marketing cookies.</li>
          </ul>
        </section>

        <section className={s.sec}>
          <h2>Why we use it</h2>
          <p>To create your pet's passport, take and deliver bookings and orders, send WhatsApp and SMS updates about them, keep the service safe, and, with your consent, measure and improve the site and our ads. [Lawful basis for each purpose to be confirmed.]</p>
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
          <p>Only those who help us serve you: the groomer, trainer or store fulfilling your booking or order, Razorpay for payments, our messaging and hosting providers, and, if you allow marketing cookies, Google and Meta. [List of processors and where data is stored to be confirmed.]</p>
        </section>

        <section className={s.sec}>
          <h2>How long we keep it</h2>
          <p>As long as needed for the purpose, or as the law requires (for example, tax records). [Retention periods to be confirmed.]</p>
        </section>

        <section className={s.sec}>
          <h2>Your rights</h2>
          <p>You can ask to access, correct or erase your personal data, withdraw consent, nominate someone to act for you, and raise a grievance. If you are not satisfied with our reply, you can approach the Data Protection Board of India.</p>
        </section>

        <section className={s.sec}>
          <h2>Contact and grievances</h2>
          <p>Grievance Officer: [name], [address]. Email <a href={`mailto:${SITE.email}`}>{SITE.email}</a>. We will reply within [timeline to be confirmed].</p>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
