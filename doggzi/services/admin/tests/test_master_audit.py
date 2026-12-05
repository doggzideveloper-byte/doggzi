from .conftest import API, console


def test_master_code_logins_merge_into_the_audit_log(ctx):
    c, S, up = ctx
    up.master_audit = [{"id": "m1", "at": "2026-12-05T04:00:00+00:00", "phone_masked": "+91 98xxx xx509", "ip": "203.0.113.5", "app": "console"}]
    rows = c.get(f"{API}/audit", headers=console()).json()
    entry = next(r for r in rows if r["module"] == "Master code")
    assert entry["who"] == "+91 98xxx xx509" and "console" in entry["what"] and "203.0.113.5" in entry["what"]


def test_master_code_filter_only_shows_master_code_rows(ctx):
    c, S, up = ctx
    up.master_audit = [{"id": "m1", "at": "2026-12-05T04:00:00+00:00", "phone_masked": "+91 98xxx xx509", "ip": "203.0.113.5", "app": "website"}]
    rows = c.get(f"{API}/audit", params={"module": "Master code"}, headers=console()).json()
    assert len(rows) == 1 and rows[0]["module"] == "Master code"


def test_other_module_filter_does_not_call_auth_master_audit(ctx):
    c, S, up = ctx
    rows = c.get(f"{API}/audit", params={"module": "Orders"}, headers=console()).json()
    assert rows == []
    assert ("GET", "auth", "/master-audit") not in [(m, s, p) for m, s, p, _, _ in up.calls]
