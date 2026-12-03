import { Badge, Header, PassportChip, SiteFooter } from "@/design-system/components";
import { SITE } from "@/content/site-config";
import { usePet } from "@/lib/passport";
import s from "./legal.module.css";

export default function RefundsPage() {
  const { pet } = usePet();
  return (
    <div style={{ minHeight: "100vh" }}>
      <Header right={pet && <PassportChip pet={pet} pop={false} />} />
      <main className={`dz-container ${s.page}`}>
        <Badge tone="draft">Draft · for review</Badge>
        <h1 className={`dz-display ${s.h1}`}>Refunds Policy</h1>
        <p className={s.meta}>Last updated: 1 December 2026. Refunds go to your original payment method within 5–7 working days.</p>

        <section className={s.sec}>
          <h2>Services</h2>
          <ul>
            <li>Free cancellation up to 2 hours before your slot.</li>
            <li>Late cancellation or no-show: 20% of the booking value is charged.</li>
            <li>Complaints about a completed visit: tell us within 48 hours and we'll redo the service or give a partial refund, depending on the issue.</li>
            <li>If a groomer or provider stops partway through for your pet's safety, you're charged only for the work done.</li>
          </ul>
        </section>

        <section className={s.sec}>
          <h2>Marketplace</h2>
          <ul>
            <li>To cancel an order before it's dispatched, contact <a href="/contact">support</a>.</li>
            <li>If you refuse an order at the door, it's refunded minus the delivery fee.</li>
            <li>Damaged item: report it within 48 hours with photos.</li>
            <li>Returns: unopened, non-food items can be returned within 7 days. Food and opened items can't be returned unless they arrived damaged or wrong.</li>
          </ul>
        </section>

        <section className={s.sec}>
          <h2>Fresh Food</h2>
          <ul>
            <li>Change or cancel an upcoming delivery by 10 pm the day before.</li>
            <li>If you cancel your subscription, undelivered meals are refunded pro-rata.</li>
            <li>Quality issues: report them within 24 hours with photos.</li>
          </ul>
        </section>

        <section className={s.sec}>
          <h2>Contact</h2>
          <p>Questions about a refund: <a href={`mailto:${SITE.email}`}>{SITE.email}</a> or <a href="/contact">contact us</a>.</p>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
