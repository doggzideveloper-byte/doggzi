import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { errMsg } from "@/lib/api";
import { inr, istDayLabel, istTime } from "@/lib/format";
import { adm, type Bundle, type BundleOrder } from "./api";
import { forms } from "./forms";
import { Act, Acts, AddBtns, Cell, SubTabs, TableModule, pulse, useAdmin } from "./kit";

const istDT = (iso: string) => `${istDayLabel(iso)} ${istTime(iso)}`;
const VERTICAL_LABEL: Record<string, string> = { fresh_food: "Fresh food", grooming: "Grooming", accessory: "Accessory" };
const FRESH_FOOD_NEXT: Record<string, string> = { pending_payment: "pending_dispatch", pending_dispatch: "sent_to_kitchen", sent_to_kitchen: "out_for_delivery", out_for_delivery: "delivered" };

export function Bundles() {
  const [sub, setSub] = useState<"bundles" | "orders">("bundles");
  const tabs = <SubTabs tabs={[["bundles", "Bundles"], ["orders", "Orders"]]} value={sub} onChange={setSub} />;
  return sub === "bundles" ? <BundlesView tabs={tabs} /> : <BundleOrdersView tabs={tabs} />;
}

function BundlesView({ tabs }: { tabs: React.ReactNode }) {
  const { flash, openAdd } = useAdmin();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["ad", "bundles"], queryFn: adm.bundles });
  const put = (x: Bundle) => { qc.setQueryData<Bundle[]>(["ad", "bundles"], (xs) => (xs || []).some((y) => y.id === x.id) ? xs!.map((y) => (y.id === x.id ? x : y)) : [x, ...(xs || [])]); pulse(x.id); };
  const toggle = async (x: Bundle) => { try { put(await adm.patchBundle(x.id, { active: !x.active })); flash(`${x.name} ${x.active ? "turned off" : "turned on"}.`); } catch (e) { flash(errMsg(e)); } };
  const rows = (q.data || []).map((x) => ({
    id: x.id, fk: x.active ? "active" : "off", tone: x.active ? undefined : "muted" as const, search: x.name,
    cells: [
      <Cell main={x.name} sub={`Worth ${inr(x.value_paise)} · you charge ${inr(x.price_paise)}`} />,
      inr(x.price_paise),
      x.items.map((i) => VERTICAL_LABEL[i.vertical]).join(", "),
      <Cell main={`${istDayLabel(x.start_at)} – ${istDayLabel(x.end_at)}`} sub={x.daily_cap ? `Cap: ${x.daily_cap}/day` : undefined} />,
      <span className="wm-chip" data-kind={x.active ? "prog" : "muted"}>{x.active ? "On" : "Off"}</span>,
      <Acts><Act danger={x.active} onClick={() => toggle(x)}>{x.active ? "Turn off" : "Turn on"}</Act></Acts>,
    ],
  }));
  return (
    <TableModule title="Bundles" note="The Christmas Bundle strip on the landing page shows whichever bundle is on and inside its date window."
      subtabs={tabs} cols={["Bundle", "Price", "Contents", "Window", "Status", ""]} rows={rows} filters={[["all", "All bundles"], ["active", "On"], ["off", "Off"]]}
      adds={<AddBtns items={[["+ Add bundle", () => openAdd(forms.bundle(put))]]} />} exportName={null} loading={q.isLoading} error={q.error} />
  );
}

function BundleOrdersView({ tabs }: { tabs: React.ReactNode }) {
  const { flash } = useAdmin();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["ad", "bundle-orders"], queryFn: adm.bundleOrders, refetchInterval: 30_000 });
  const put = (o: BundleOrder) => { qc.setQueryData<BundleOrder[]>(["ad", "bundle-orders"], (xs) => (xs || []).map((x) => (x.id === o.id ? o : x))); pulse(o.id); };
  const advance = async (subId: string, status: string) => {
    try { put(await adm.patchBundleSubOrder(subId, { status })); flash(`Fresh-food leg set to ${status.replace(/_/g, " ")}.`); } catch (e) { flash(errMsg(e)); }
  };
  const retry = async (subId: string) => {
    try { put(await adm.patchBundleSubOrder(subId, { status: "created", note: "Fixed manually by ops" })); flash("Marked as fixed."); } catch (e) { flash(errMsg(e)); }
  };
  const rows = (q.data || []).flatMap((o) =>
    o.sub_orders.map((so) => ({
      id: so.id, fk: so.status === "failed" ? "failed" : so.vertical === "fresh_food" && so.status !== "delivered" ? "needs_dispatch" : "ok",
      tone: so.status === "failed" ? "alert" as const : undefined, search: `${o.id} ${VERTICAL_LABEL[so.vertical]}`,
      cells: [
        <Cell main={`#${o.id.slice(0, 6).toUpperCase()}`} sub={istDT(o.created_at)} />,
        VERTICAL_LABEL[so.vertical],
        inr(o.total_paise),
        <span className="wm-chip" data-kind={so.status === "failed" ? "alert" : so.status === "delivered" || so.status === "created" ? "done" : "prog"}>{so.status.replace(/_/g, " ")}</span>,
        so.note || "—",
        <Acts>
          {so.vertical === "fresh_food" && FRESH_FOOD_NEXT[so.status] && <Act onClick={() => advance(so.id, FRESH_FOOD_NEXT[so.status])}>Mark {FRESH_FOOD_NEXT[so.status].replace(/_/g, " ")}</Act>}
          {so.status === "failed" && <Act onClick={() => retry(so.id)}>Mark fixed</Act>}
        </Acts>,
      ],
    })),
  );
  return (
    <TableModule title="Bundle orders" note="Fresh-food legs have no kitchen system — dispatch them by phone/WhatsApp, then advance the status here. Failed grooming/accessory legs need a manual fix (the payment already went through)."
      subtabs={tabs} cols={["Order", "Leg", "Total", "Status", "Note", ""]} rows={rows} minWidth="60rem"
      filters={[["all", "Everything"], ["needs_dispatch", "Needs dispatch"], ["failed", "Failed — needs a fix"]]} exportName={null} loading={q.isLoading} error={q.error} />
  );
}
