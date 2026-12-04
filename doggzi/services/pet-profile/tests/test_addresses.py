import uuid

from .conftest import API, auth, user_token


def _addr(**kw):
    return {"line1": "12 Sushant Lok", "city": "Gurgaon", "pincode": "122002", **kw}


def test_addresses_require_login(client):
    assert client.get(f"{API}/addresses").status_code == 401
    assert client.post(f"{API}/addresses", json=_addr()).status_code == 401


def test_create_and_list_own_addresses_only(client):
    tok_a, tok_b = user_token(), user_token()
    r = client.post(f"{API}/addresses", json=_addr(label="Home"), headers=auth(tok_a))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["label"] == "Home" and body["pincode"] == "122002" and body["is_default"] is False

    client.post(f"{API}/addresses", json=_addr(label="Other"), headers=auth(tok_b))

    mine = client.get(f"{API}/addresses", headers=auth(tok_a)).json()
    assert [a["label"] for a in mine] == ["Home"]


def test_first_default_and_switching_default(client):
    tok = user_token()
    a1 = client.post(f"{API}/addresses", json=_addr(label="Home", is_default=True), headers=auth(tok)).json()
    a2 = client.post(f"{API}/addresses", json=_addr(label="Office", is_default=True), headers=auth(tok)).json()
    assert a2["is_default"] is True

    mine = client.get(f"{API}/addresses", headers=auth(tok)).json()
    by_label = {a["label"]: a for a in mine}
    assert by_label["Office"]["is_default"] is True
    assert by_label["Home"]["is_default"] is False
    assert mine[0]["label"] == "Office"  # default sorts first

    r = client.patch(f"{API}/addresses/{a1['id']}/default", headers=auth(tok))
    assert r.status_code == 200 and r.json()["is_default"] is True
    mine = {a["label"]: a["is_default"] for a in client.get(f"{API}/addresses", headers=auth(tok)).json()}
    assert mine == {"Home": True, "Office": False}


def test_delete_address_is_owner_scoped(client):
    tok_a, tok_b = user_token(), user_token()
    a = client.post(f"{API}/addresses", json=_addr(), headers=auth(tok_a)).json()

    assert client.delete(f"{API}/addresses/{a['id']}", headers=auth(tok_b)).status_code == 404
    assert client.delete(f"{API}/addresses/{a['id']}", headers=auth(tok_a)).status_code == 204
    assert client.get(f"{API}/addresses", headers=auth(tok_a)).json() == []


def test_default_patch_requires_ownership(client):
    tok_a, tok_b = user_token(), user_token()
    a = client.post(f"{API}/addresses", json=_addr(), headers=auth(tok_a)).json()
    assert client.patch(f"{API}/addresses/{a['id']}/default", headers=auth(tok_b)).status_code == 404


def test_pincode_must_be_six_digits(client):
    tok = user_token()
    for bad in ["1234", "abcdef", "12345678", ""]:
        r = client.post(f"{API}/addresses", json=_addr(pincode=bad), headers=auth(tok))
        assert r.status_code == 422, bad


def test_unknown_address_id_is_404_not_500(client):
    tok = user_token()
    bogus = str(uuid.uuid4())
    assert client.delete(f"{API}/addresses/{bogus}", headers=auth(tok)).status_code == 404
    assert client.patch(f"{API}/addresses/{bogus}/default", headers=auth(tok)).status_code == 404
