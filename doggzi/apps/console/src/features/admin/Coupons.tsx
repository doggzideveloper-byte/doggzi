import { useQuery, useQueryClient } from "@tanstack/react-query";
import { errMsg } from "@/lib/api";
import { inr, istDayLabel } from "@/lib/format";
import { adm, type Coupon } from "./api";
import { Act, Acts, AddBtns, Cell, TableModule, pulse, useAdmin } from "./kit";
import { forms } from "./forms";

const SCOPE_LABEL: Record<string, string> = { services: "Services", marketplace: "Marketplace", bundle: "Bundle", all: "All checkouts" };

export function Coupons() {
  const { flash, openAdd } = useAdmin();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["ad", "coupons"], queryFn: adm.coupons });
  const put = (x: Coupon) => { qc.setQueryData<Coupon[]>(["ad", "coupons"], (xs) => (xs || []).some((y) => y.id === x.id) ? xs!.map((y) => (y.id === x.id ? x : y)) : [x, ...(xs || [])]); pulse(x.id); };
  const toggle = async (x: Coupon) => { try { put(await adm.patchCoupon(x.id, { active: !x.active })); flash(`${x.code} ${x.active ? "paused" : "resumed"}.`); } catch (e) { flash(errMsg(e)); } };
  const now = Date.now();
  const rows = (q.data || []).map((x) => {
    const expired = new Date(x.valid_to).getTime() < now;
    const limitHit = x.total_limit != null && x.redeemed_count >= x.total_limit;
    return {
      id: x.id, fk: !x.active ? "paused" : expired ? "expired" : "active", tone: (!x.active || expired ? "muted" : undefined) as "muted" | undefined, search: x.code,
      cells: [
        <Cell main={x.code} sub={SCOPE_LABEL[x.scope]} />,
        x.type === "percent" ? `${x.value}%${x.max_discount_paise ? ` (up to ${inr(x.max_discount_paise)})` : ""}` : inr(x.value),
        x.min_order_paise ? inr(x.min_order_paise) : "—",
        <Cell main={`${x.redeemed_count}${x.total_limit ? ` / ${x.total_limit}` : ""}`} sub={inr(x.redeemed_total_paise)} />,
        <Cell main={`Until ${istDayLabel(x.valid_to)}`} sub={expired ? "Expired" : x.first_order_only ? "First order only" : undefined} />,
        <span className="wm-chip" data-kind={!x.active ? "muted" : expired || limitHit ? "alert" : "prog"}>{!x.active ? "Paused" : expired ? "Expired" : limitHit ? "Limit reached" : "Active"}</span>,
        <Acts><Act onClick={() => toggle(x)}>{x.active ? "Pause" : "Resume"}</Act></Acts>,
      ],
    };
  });
  return (
    <TableModule title="Coupons" note="Shared by Services, Marketplace and the Christmas Bundle checkouts. The server always re-validates and re-prices at checkout."
      cols={["Code", "Discount", "Min order", "Redeemed", "Valid", "Status", ""]} rows={rows}
      filters={[["all", "All coupons"], ["active", "Active"], ["paused", "Paused"], ["expired", "Expired"]]}
      adds={<AddBtns items={[["+ Add coupon", () => openAdd(forms.coupon(put))]]} />} exportName={null} searchPh="Search by code" loading={q.isLoading} error={q.error} />
  );
}
