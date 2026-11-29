"""Loading what Facebook shows (a one-off load now, the Chrome extension later) must be safe to repeat and must never
overwrite what you decided here."""

PAYLOAD = {
    "items": [
        {
            "title": "Coffee / Bar Cart for Sale",
            "asking_price": 50,
            "inquiries": [
                {"buyer_name": "Vanessa", "first_asked_at": "2026-11-10T17:24:00", "replied": True, "thread_key": "t1"},
                {"buyer_name": "Rachel", "first_asked_at": "2026-11-17T10:30:00", "offer": 20, "thread_key": "t2"},
            ],
        }
    ]
}


def test_import_creates_items_and_buyers(client):
    result = client.post("/api/import", json=PAYLOAD).json()
    assert result == {"items_created": 1, "inquiries_created": 2, "inquiries_updated": 0}
    item = client.get("/api/items").json()[0]
    assert (item["title"], item["asking_price"], item["total"], item["best_offer"]) == ("Coffee / Bar Cart for Sale", 50, 2, 20)


def test_importing_again_changes_nothing(client):
    client.post("/api/import", json=PAYLOAD)
    again = client.post("/api/import", json=PAYLOAD).json()
    assert again == {"items_created": 0, "inquiries_created": 0, "inquiries_updated": 2}
    assert client.get("/api/items").json()[0]["total"] == 2


def test_importing_again_keeps_what_you_set_here_but_adds_what_facebook_knows(client):
    client.post("/api/import", json=PAYLOAD)
    item_id = client.get("/api/items").json()[0]["id"]
    rachel = next(p for p in client.get(f"/api/items/{item_id}/inquiries").json() if p["buyer_name"] == "Rachel")
    client.patch(f"/api/inquiries/{rachel['id']}", json={"status": "passed", "note": "someone else had a full offer"})
    changed = {"items": [{"title": "Coffee / Bar Cart for Sale", "inquiries": [
        {"buyer_name": "Rachel", "first_asked_at": "2026-11-17T10:30:00", "replied": True, "offer": 25, "thread_key": "t2",
         "chat_url": "https://www.facebook.com/messages/t/123/"}]}]}
    client.post("/api/import", json=changed)
    rachel = next(p for p in client.get(f"/api/items/{item_id}/inquiries").json() if p["buyer_name"] == "Rachel")
    assert (rachel["status"], rachel["note"]) == ("passed", "someone else had a full offer")  # kept
    assert (rachel["replied"], rachel["offer"], rachel["chat_url"]) == (True, 20, "https://www.facebook.com/messages/t/123/")  # learned, offer kept


def test_an_import_fills_an_empty_offer_but_never_replaces_one_already_on_file(client):
    client.post("/api/import", json={"items": [{"title": "Lamp", "inquiries": [{"buyer_name": "May", "first_asked_at": "2026-11-22T09:39:00"}]}]})
    ask = {"buyer_name": "May", "first_asked_at": "2026-11-22T09:39:00", "offer": 12}
    client.post("/api/import", json={"items": [{"title": "Lamp", "inquiries": [ask]}]})
    assert client.get("/api/items").json()[0]["best_offer"] == 12
    client.post("/api/import", json={"items": [{"title": "Lamp", "inquiries": [{**ask, "offer": 30}]}]})
    assert client.get("/api/items").json()[0]["best_offer"] == 12


def test_a_dry_run_says_what_would_happen_and_saves_nothing(client):
    result = client.post("/api/import?dry_run=true", json=PAYLOAD).json()
    assert result == {"items_created": 1, "inquiries_created": 2, "inquiries_updated": 0}
    assert client.get("/api/items").json() == []
    client.post("/api/import", json=PAYLOAD)
    again = client.post("/api/import?dry_run=true", json=PAYLOAD).json()
    assert again == {"items_created": 0, "inquiries_created": 0, "inquiries_updated": 2}


def test_buyers_without_a_chat_id_are_matched_by_name_and_time(client):
    body = {"items": [{"title": "Lamp", "inquiries": [{"buyer_name": "May", "first_asked_at": "2026-11-22T09:39:00"}]}]}
    client.post("/api/import", json=body)
    assert client.post("/api/import", json=body).json()["inquiries_created"] == 0
    assert client.get("/api/items").json()[0]["total"] == 1


def test_a_listing_with_no_price_gets_one_from_a_later_import_but_never_loses_its_own(client):
    client.post("/api/import", json={"items": [{"title": "Roller", "inquiries": []}]})
    client.post("/api/import", json={"items": [{"title": "Roller", "asking_price": 10, "inquiries": []}]})
    assert client.get("/api/items").json()[0]["asking_price"] == 10
    client.post("/api/import", json={"items": [{"title": "Roller", "asking_price": 99, "inquiries": []}]})
    assert client.get("/api/items").json()[0]["asking_price"] == 10
