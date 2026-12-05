from .conftest import API, console


def test_leads_combines_leads_pending_orders_and_bookings(ctx):
    c, _, _ = ctx
    rows = c.get(f"{API}/leads", headers=console()).json()
    kinds = {r["kind"] for r in rows}
    assert kinds == {"lead", "pending_order", "pending_booking"}
    assert len(rows) == 3


def test_ops_sees_masked_phones_admin_sees_full(ctx):
    c, _, _ = ctx
    ops_rows = c.get(f"{API}/leads", headers=console(("OPS",))).json()
    admin_rows = c.get(f"{API}/leads", headers=console()).json()
    lead_ops = next(r for r in ops_rows if r["kind"] == "lead")
    lead_admin = next(r for r in admin_rows if r["kind"] == "lead")
    assert lead_ops["phone"] == "+91 98xxx xx210" and lead_admin["phone"] == "+91 98765 43210"


def test_patch_lead_requires_login(ctx):
    c, _, _ = ctx
    lead_id = "00000000-0000-0000-0000-000000000001"
    assert c.patch(f"{API}/leads/{lead_id}", json={"status": "contacted"}).status_code == 401


def test_patch_lead_refused_for_vendor_and_provider(ctx):
    c, _, _ = ctx
    lead_id = "00000000-0000-0000-0000-000000000001"
    assert c.patch(f"{API}/leads/{lead_id}", json={"status": "contacted"}, headers=console(("VENDOR",))).status_code == 403


def test_ops_can_mark_a_lead_contacted(ctx):
    c, _, up = ctx
    lead_id = up.lead["id"]
    r = c.patch(f"{API}/leads/{lead_id}", json={"status": "contacted"}, headers=console(("OPS",)))
    assert r.status_code == 200 and r.json()["status_label"] == "Contacted" and r.json()["phone"] == "+91 98xxx xx210"


def test_leads_csv_export_is_admin_only(ctx):
    c, _, _ = ctx
    assert c.get(f"{API}/export/leads.csv", headers=console(("OPS",))).status_code == 403
    r = c.get(f"{API}/export/leads.csv", headers=console())
    assert r.status_code == 200 and "Priya Sharma" in r.text and "+91 98765 43210" in r.text  # ADMIN export shows the full phone
