import { useQuery, useQueryClient } from "@tanstack/react-query";
import { errMsg } from "@/lib/api";
import { inr, istDayLabel, istTime } from "@/lib/format";
import { adm, type PaymentLink } from "./api";
import { Act, Acts, AddBtns, Cell, TableModule, pulse, useAdmin } from "./kit";
import { forms } from "./forms";

const STATUS_LABEL: Record<PaymentLink["status"], string> = { created: "Open", paid: "Paid", expired: "Expired", cancelled: "Cancelled" };
const STATUS_KIND: Record<PaymentLink["status"], string> = { created: "prog", paid: "done", expired: "muted", cancelled: "muted" };
const istDT = (iso: string | null) => (iso ? `${istDayLabel(iso)} ${istTime(iso)}` : "—");
const waText = (l: PaymentLink) => `Hi${l.customer_name ? ` ${l.customer_name}` : ""}, here's your Doggzi payment link for ${inr(l.amount_paise)}${l.bill_note ? ` (${l.bill_note})` : ""}: ${l.short_url}`;

export function PaymentLinks() {
  const { ask, flash, openAdd } = useAdmin();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["ad", "payment-links"], queryFn: adm.paymentLinks });
  const put = (x: PaymentLink) => {
    qc.setQueryData<PaymentLink[]>(["ad", "payment-links"], (xs) => (xs || []).some((y) => y.id === x.id) ? xs!.map((y) => (y.id === x.id ? x : y)) : [x, ...(xs || [])]);
    pulse(x.id);
  };
  const copy = async (l: PaymentLink) => {
    try { await navigator.clipboard.writeText(l.short_url || ""); flash("Link copied."); } catch { flash("Couldn't copy — long-press the link instead."); }
  };
  const cancel = (l: PaymentLink) => ask({
    title: "Cancel this payment link?", body: `${inr(l.amount_paise)}${l.customer_name ? ` for ${l.customer_name}` : ""}. It can no longer be paid once cancelled.`,
    word: "CANCEL", cta: "Cancel link",
    run: async () => { try { put(await adm.cancelPaymentLink(l.id)); flash("Link cancelled."); } catch (e) { flash(errMsg(e)); } },
  });
  const reconcile = (l: PaymentLink) => ask({
    title: "Reconcile this payment", body: `Tag ${inr(l.amount_paise)}${l.customer_name ? ` from ${l.customer_name}` : ""} to an order or booking.`,
    word: "RECONCILE", cta: "Save",
    fields: [{ key: "order_id", label: "Order ID", help: "The order or booking's ID, from Orders / Bookings." }],
    run: async (f) => { try { put(await adm.reconcilePaymentLink(l.id, { linked_order_id: f.order_id || null })); flash("Reconciled."); } catch (e) { flash(errMsg(e)); } },
  });
  const rows = (q.data || []).map((l) => ({
    id: l.id, fk: l.status, tone: (l.status === "created" ? undefined : l.status === "paid" ? undefined : "muted") as "muted" | undefined,
    search: `${l.customer_name || ""} ${l.customer_phone || ""} ${l.bill_note || ""}`,
    cells: [
      <Cell main={inr(l.amount_paise)} sub={l.bill_note} />,
      <Cell main={l.customer_name || "—"} sub={l.customer_phone} />,
      <span className="wm-chip" data-kind={STATUS_KIND[l.status]}>{STATUS_LABEL[l.status]}</span>,
      l.expires_at ? istDT(l.expires_at) : "—",
      l.linked_order_id ? <Cell main="Reconciled" sub={l.linked_order_id.slice(0, 8).toUpperCase()} /> : "—",
      <Acts>
        {l.short_url && <Act onClick={() => copy(l)}>Copy link</Act>}
        {l.short_url && l.customer_phone && <Act onClick={() => window.open(`https://wa.me/91${l.customer_phone}?text=${encodeURIComponent(waText(l))}`, "_blank", "noopener,noreferrer")}>Send on WhatsApp</Act>}
        {l.status === "created" && <Act danger onClick={() => cancel(l)}>Cancel</Act>}
        {l.status === "paid" && !l.linked_order_id && <Act onClick={() => reconcile(l)}>Reconcile</Act>}
      </Acts>,
    ],
  }));
  return (
    <TableModule title="Payment links" note="Razorpay texts or emails the link itself when you give a customer's phone or email — otherwise, copy or WhatsApp it to them yourself."
      cols={["Amount", "Customer", "Status", "Expires (IST)", "Linked to", ""]} rows={rows}
      filters={[["all", "All links"], ["created", "Open"], ["paid", "Paid"], ["expired", "Expired"], ["cancelled", "Cancelled"]]}
      adds={<AddBtns items={[["+ New link", () => openAdd(forms.paymentLink(put))], ["Pay Doggzi (razorpay.me)", () => window.open("https://razorpay.me/@doggzi", "_blank", "noopener,noreferrer")]]} />}
      exportName={null} searchPh="Search name or phone" loading={q.isLoading} error={q.error} />
  );
}
