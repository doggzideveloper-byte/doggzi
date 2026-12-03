import { Badge, Header, PassportChip, SiteFooter } from "@/design-system/components";
import { SITE } from "@/content/site-config";
import { usePet } from "@/lib/passport";
import s from "./legal.module.css";

/** Terms of Service. The limitation-of-liability and indemnity clause is deliberately left for a lawyer
to draft, not filled with placeholder legal text. */
export default function TermsPage() {
  const { pet } = usePet();
  return (
    <div style={{ minHeight: "100vh" }}>
      <Header right={pet && <PassportChip pet={pet} pop={false} />} />
      <main className={`dz-container ${s.page}`}>
        <Badge tone="draft">Draft · for review</Badge>
        <h1 className={`dz-display ${s.h1}`}>Terms of Service</h1>
        <p className={s.meta}>Last updated: 1 December 2026. These terms govern your use of the Doggzi website and app.</p>

        <section className={s.sec}>
          <h2>Who we are</h2>
          <p>{SITE.company} (CIN {SITE.cin}), registered office {SITE.registeredOffice}. FSSAI Licence No. {SITE.fssai} (State licence, valid till {SITE.fssaiValidTill}).</p>
        </section>

        <section className={s.sec}>
          <h2>The service</h2>
          <p>Doggzi lets you create a pet passport, and book Fresh Food (via the app), Services or Marketplace orders for your dog or cat in Delhi NCR. By using the site or app, you agree to these terms.</p>
        </section>

        <section className={s.sec}>
          <h2>Our partners</h2>
          <p>Groomers, trainers, vets, stores and kitchens on Doggzi are independent contractors or independent businesses, not Doggzi employees. They are responsible for the service or product they provide, within the standards we set for working with us.</p>
        </section>

        <section className={s.sec}>
          <h2>Pricing and GST</h2>
          <p>Prices shown include GST unless stated otherwise. Invoices carry GST details as required by law.</p>
        </section>

        <section className={s.sec}>
          <h2>Fresh Food subscriptions</h2>
          <p>You can change, pause or cancel an upcoming Fresh Food delivery until <strong>10 pm the day before</strong> it's due. Changes after that cut-off apply from the next delivery.</p>
        </section>

        <section className={s.sec}>
          <h2>Marketplace</h2>
          <p>Marketplace follows the Consumer Protection (E-Commerce) Rules, 2020. Each listing names its seller — a local store, not Doggzi — who is responsible for the product sold. We acknowledge marketplace complaints within 48 hours and resolve them within a month.</p>
        </section>

        <section className={s.sec}>
          <h2>Payments and refunds</h2>
          <p>Payments are processed by Razorpay. Cancellations and refunds follow our <a href="/refunds">Refunds policy</a>.</p>
        </section>

        <section className={s.sec}>
          <h2>Limitation of liability and indemnity</h2>
          <p className={s.pending}>[LAWYER TO DRAFT: limitation of liability and indemnity clause]</p>
        </section>

        <section className={s.sec}>
          <h2>Governing law and jurisdiction</h2>
          <p>These terms are governed by the laws of India. Courts at Gurugram, Haryana have exclusive jurisdiction over any dispute.</p>
        </section>

        <section className={s.sec}>
          <h2>Changes to these terms</h2>
          <p>We may update these terms from time to time. We'll post the new version here with an updated date.</p>
        </section>

        <section className={s.sec}>
          <h2>Contact</h2>
          <p>Questions about these terms: <a href={`mailto:${SITE.email}`}>{SITE.email}</a> or <a href="/contact">contact us</a>.</p>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
