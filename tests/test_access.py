"""Who can reach the app, and that one person can never see another's items.

Only administrators have an account (this is a private tracker). In production sign-in is the dashboard's session cookie
(OIDC): signed out is sent to sign in, signed in but not an administrator is refused, and two administrators each see only
their own data."""
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from shared_python import auth, settings

from app import config
from app.main import app

ISSUER = "https://login.example.com"
CLIENT = "client-123"
FRONT = "https://dashboard.example.org"
ALICE = "alice@example.com"
BOB = "bob@example.com"
STRANGER = "stranger@example.com"
BOBS_ITEM = "SECRET-BOB-ITEM-XYZ"


@pytest.fixture(scope="module")
def key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture()
def production(monkeypatch, key):
    monkeypatch.setattr(settings, "ENV", "production")
    monkeypatch.setattr(config, "ADMIN_EMAILS", {ALICE, BOB})
    monkeypatch.setattr(settings, "OIDC_ISSUER", ISSUER)
    monkeypatch.setattr(settings, "OIDC_AUDIENCE", CLIENT)
    monkeypatch.setattr(settings, "OIDC_LOGIN_URL", FRONT + "/auth/login")
    monkeypatch.setattr(auth, "_oidc_signing_key", lambda _t: key.public_key())


@pytest.fixture()
def person(key, production):
    def make(email):
        claims = {"iss": ISSUER, "aud": CLIENT, "exp": int(time.time()) + 300, "email": email, "email_verified": True}
        c = TestClient(app, base_url="https://sell.example.org", follow_redirects=False)
        c.cookies.set("oidc_session", jwt.encode(claims, key, algorithm="RS256"))
        return c

    return make


def every_route():
    for shown, operations in app.openapi()["paths"].items():
        for method in operations:
            yield method.upper(), shown


def test_signed_out_visitors_get_nothing(production):
    signed_out = TestClient(app, base_url="https://sell.example.org", follow_redirects=False)
    for path in ("/", "/api/items", "/api/schedule", "/api/me", "/static-file-that-does-not-exist.js"):
        assert signed_out.get(path).status_code in (302, 401), path


def test_someone_who_is_not_an_administrator_and_was_never_added_is_refused_everywhere(person):
    stranger = person(STRANGER)
    for path in ("/", "/api/items", "/api/schedule", "/api/me"):
        assert stranger.get(path).status_code == 403, path
    assert stranger.post("/api/items", json={"title": "sneaky"}).status_code == 403
    assert stranger.post("/api/import", json={"items": []}).status_code == 403


def test_an_administrator_gets_an_account_on_first_sign_in(person):
    alice = person(ALICE)
    me = alice.get("/api/me")
    assert me.status_code == 200 and me.json()["email"] == ALICE and me.json()["is_admin"] is True


def test_two_administrators_never_see_each_others_items_or_buyers(person):
    alice, bob = person(ALICE), person(BOB)
    item = bob.post("/api/items", json={"title": BOBS_ITEM, "asking_price": 9}).json()
    buyer = bob.post(f"/api/items/{item['id']}/inquiries", json={"buyer_name": "Zed", "first_asked_at": "2026-11-21T10:00:00",
                                                              "offer": 5, "pickup_at": "2026-11-29T10:00:00"}).json()
    assert alice.get("/api/items").json() == []
    assert alice.get("/api/schedule").json() == []
    assert BOBS_ITEM not in alice.get("/api/items").text
    # Every way of reaching Bob's rows by id is a 404 for Alice, and changes nothing.
    assert alice.get(f"/api/items/{item['id']}/inquiries").status_code == 404
    assert alice.patch(f"/api/items/{item['id']}", json={"title": "mine now"}).status_code == 404
    assert alice.delete(f"/api/items/{item['id']}").status_code == 404
    assert alice.patch(f"/api/inquiries/{buyer['id']}", json={"note": "hacked"}).status_code == 404
    assert alice.delete(f"/api/inquiries/{buyer['id']}").status_code == 404
    assert alice.post(f"/api/items/{item['id']}/inquiries", json={"buyer_name": "x", "first_asked_at": "2026-11-21T10:00:00"}).status_code == 404
    again = bob.get(f"/api/items/{item['id']}/inquiries").json()
    assert [(p["buyer_name"], p["note"]) for p in again] == [("Zed", None)]


def test_an_import_only_ever_lands_in_the_importers_own_account(person):
    alice, bob = person(ALICE), person(BOB)
    body = {"items": [{"title": "Same title", "inquiries": [{"buyer_name": "A", "first_asked_at": "2026-11-21T10:00:00", "thread_key": "same"}]}]}
    assert bob.post("/api/import", json=body).json()["inquiries_created"] == 1
    # Alice importing the very same title and chat id makes her OWN rows; it neither updates nor reveals Bob's.
    assert alice.post("/api/import", json=body).json() == {"items_created": 1, "inquiries_created": 1, "inquiries_updated": 0}
    assert alice.get("/api/items").json()[0]["total"] == 1 and bob.get("/api/items").json()[0]["total"] == 1


def test_no_route_is_reachable_without_signing_in(production):
    signed_out = TestClient(app, base_url="https://sell.example.org", follow_redirects=False)
    for method, path in every_route():
        concrete = path.replace("{item_id}", "1").replace("{inquiry_id}", "1")
        resp = signed_out.request(method, concrete, json={} if method in ("POST", "PATCH") else None)
        if concrete == "/api/version":
            continue
        assert resp.status_code in (302, 401), (method, path, resp.status_code)


EXTENSION = "chrome-extension://nnldcaihgiilipfhnfmkfmdijfpjjohd"


def test_the_marketplace_extension_can_import_only_when_its_address_is_trusted(person, monkeypatch):
    """The extension posts from its own origin with the person's session cookie. The cross-site guard refuses that unless the
    extension's address is listed in CSRF_TRUSTED_ORIGINS (README, 'Set it up')."""
    alice = person(ALICE)
    headers = {"Origin": EXTENSION, "Sec-Fetch-Site": "none"}
    body = {"items": []}
    monkeypatch.setattr(settings, "CSRF_TRUSTED_ORIGINS", None)
    assert alice.post("/api/import?dry_run=true", json=body, headers=headers).status_code == 403
    monkeypatch.setattr(settings, "CSRF_TRUSTED_ORIGINS", EXTENSION)
    assert alice.post("/api/import?dry_run=true", json=body, headers=headers).status_code == 200
    # Trusting the extension does not let a stranger in: the person must still be signed in as an administrator.
    stranger = person(STRANGER)
    assert stranger.post("/api/import?dry_run=true", json=body, headers=headers).status_code == 403


FRIEND = "friend@example.com"


def test_a_friend_an_administrator_lets_in_gets_their_own_private_account(person):
    alice, friend = person(ALICE), person(FRIEND)
    assert friend.get("/api/me").status_code == 403  # not added yet
    added = alice.post("/api/users", json={"email": "  Friend@Example.com "})
    assert added.status_code == 200 and added.json()["status"] == "active" and added.json()["is_admin"] is False
    me = friend.get("/api/me")
    assert me.status_code == 200 and me.json()["email"] == FRIEND and me.json()["is_admin"] is False
    # Their data is theirs alone, and an administrator's is invisible to them (and theirs to the administrator).
    item = alice.post("/api/items", json={"title": BOBS_ITEM, "asking_price": 9}).json()
    assert friend.get("/api/items").json() == [] and BOBS_ITEM not in friend.get("/api/items").text
    assert friend.get(f"/api/items/{item['id']}/inquiries").status_code == 404
    assert friend.patch(f"/api/items/{item['id']}", json={"title": "mine now"}).status_code == 404
    assert friend.delete(f"/api/items/{item['id']}").status_code == 404
    friends_item = friend.post("/api/items", json={"title": "Friend's lamp"}).json()
    assert "Friend's lamp" not in alice.get("/api/items").text
    assert alice.get(f"/api/items/{friends_item['id']}/inquiries").status_code == 404
    body = {"items": [{"title": "Imported", "inquiries": [{"buyer_name": "A", "first_asked_at": "2026-11-21T10:00:00"}]}]}
    assert friend.post("/api/import", json=body).json()["inquiries_created"] == 1
    assert [i["title"] for i in alice.get("/api/items").json()] == [BOBS_ITEM]


def test_a_removed_friend_is_refused_and_can_be_restored_with_their_data_kept(person):
    alice, friend = person(ALICE), person(FRIEND)
    user = alice.post("/api/users", json={"email": FRIEND}).json()
    friend.post("/api/items", json={"title": "Friend's lamp"})
    assert alice.patch(f"/api/users/{user['id']}", json={"status": "removed"}).json()["status"] == "removed"
    for path in ("/", "/api/items", "/api/me", "/api/schedule"):
        assert friend.get(path).status_code == 403, path
    assert friend.post("/api/import", json={"items": []}).status_code == 403
    assert alice.post("/api/users", json={"email": FRIEND}).json()["status"] == "active"
    assert [i["title"] for i in friend.get("/api/items").json()] == ["Friend's lamp"]


def test_only_administrators_manage_who_has_access(person):
    alice, friend, stranger = person(ALICE), person(FRIEND), person(STRANGER)
    alice.post("/api/users", json={"email": FRIEND})
    mine = alice.get("/api/users").json()
    assert {(u["email"], u["is_admin"]) for u in mine if u["email"] != config.DEV_USER_EMAIL} == {(ALICE, True), (FRIEND, False)}
    friend_id = next(u["id"] for u in mine if u["email"] == FRIEND)
    alice_id = next(u["id"] for u in mine if u["email"] == ALICE)
    for who in (friend, stranger):
        assert who.get("/api/users").status_code == 403
        assert who.post("/api/users", json={"email": STRANGER}).status_code == 403
        assert who.patch(f"/api/users/{friend_id}", json={"status": "removed"}).status_code == 403
    assert stranger.get("/api/me").status_code == 403  # asking did not let them in
    assert alice.patch(f"/api/users/{alice_id}", json={"status": "removed"}).status_code == 409  # an administrator's access can't be changed
    assert alice.patch("/api/users/9999", json={"status": "removed"}).status_code == 404
    assert alice.post("/api/users", json={"email": "not-an-email"}).status_code == 400
    assert alice.get("/api/me").status_code == 200


def test_the_stats_are_for_administrators_and_count_without_showing_anything(person):
    alice, friend = person(ALICE), person(FRIEND)
    alice.post("/api/users", json={"email": FRIEND})
    item = friend.post("/api/items", json={"title": BOBS_ITEM}).json()
    friend.post(f"/api/items/{item['id']}/inquiries", json={"buyer_name": "Zed", "first_asked_at": "2026-11-21T10:00:00"})
    assert friend.get("/api/admin/stats").status_code == 403
    body = alice.get("/api/admin/stats")
    assert body.status_code == 200
    accounts = {a["email"]: a for a in body.json()["accounts"]}
    assert accounts[FRIEND]["counts"] == {"items": 1, "buyers": 1} and accounts[ALICE]["counts"] == {"items": 0, "buyers": 0}
    assert BOBS_ITEM not in body.text and "Zed" not in body.text


def test_finished_tutorials_go_to_the_dashboard_as_sales_and_only_for_someone_let_in(person, monkeypatch):
    import requests

    sent = []

    class Reply:
        status_code = 200

        def json(self):
            return {"done": {"around": "2026-12-01T10:00:00Z"}}

    def request(method, url, **kwargs):
        sent.append((method, url))
        return Reply()

    monkeypatch.setattr(settings, "DASHBOARD_API_BASE", "http://127.0.0.1:8090")
    monkeypatch.setattr(requests, "request", request)
    stranger = person(STRANGER)
    assert stranger.get("/api/tutorials/progress").status_code == 403
    assert stranger.post("/api/tutorials/progress", json={"done": ["around"]}).status_code == 403
    assert sent == []  # the accounts gate comes first
    alice = person(ALICE)
    assert alice.get("/api/tutorials/progress").json() == {"done": {"around": "2026-12-01T10:00:00Z"}}
    assert alice.post("/api/tutorials/progress", json={"done": ["around"]}).status_code == 200
    assert sent == [("GET", "http://127.0.0.1:8090/internal/tutorials/sales"), ("POST", "http://127.0.0.1:8090/internal/tutorials/sales")]
