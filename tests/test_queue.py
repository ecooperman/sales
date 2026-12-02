"""The heart of the app: an item, the people who asked about it in the order they asked, their offers and pickup times."""


def ask(client, item_id, name, when, **extra):
    body = {"buyer_name": name, "first_asked_at": when, **extra}
    resp = client.post(f"/api/items/{item_id}/inquiries", json=body)
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_queue_is_in_the_order_people_first_asked_not_the_order_they_were_entered(client, item):
    ask(client, item["id"], "Second", "2026-11-22T09:52:00")
    ask(client, item["id"], "First", "2026-11-21T18:08:00")
    ask(client, item["id"], "Third", "2026-11-23T08:43:00")
    people = client.get(f"/api/items/{item['id']}/inquiries").json()
    assert [(p["buyer_name"], p["position"]) for p in people] == [("First", 1), ("Second", 2), ("Third", 3)]


def test_a_new_buyer_reports_where_they_stand(client, item):
    ask(client, item["id"], "Early", "2026-11-21T10:00:00")
    late = ask(client, item["id"], "Late", "2026-11-25T10:00:00")
    assert late["position"] == 2


def test_item_summary_counts_and_best_offer(client, item):
    ask(client, item["id"], "A", "2026-11-21T10:00:00", offer=30)
    b = ask(client, item["id"], "B", "2026-11-21T11:00:00", offer=50)
    ask(client, item["id"], "C", "2026-11-21T12:00:00")
    summary = client.get("/api/items").json()[0]
    assert (summary["total"], summary["waiting"], summary["scheduled"], summary["best_offer"]) == (3, 3, 0, 50)
    # Passing on the person with the best offer takes their offer out of the headline.
    client.patch(f"/api/inquiries/{b['id']}", json={"status": "passed"})
    summary = client.get("/api/items").json()[0]
    assert (summary["waiting"], summary["best_offer"]) == (2, 30)


def test_giving_a_pickup_time_schedules_the_person_and_clearing_it_puts_them_back(client, item):
    person = ask(client, item["id"], "Skyelar", "2026-11-22T09:52:00")
    client.patch(f"/api/inquiries/{person['id']}", json={"pickup_at": "2026-11-28T15:00:00", "pickup_place": "Center on Halsted"})
    got = client.get(f"/api/items/{item['id']}/inquiries").json()[0]
    assert got["status"] == "scheduled" and got["pickup_place"] == "Center on Halsted"
    assert [p["buyer_name"] for p in client.get("/api/schedule").json()] == ["Skyelar"]
    client.patch(f"/api/inquiries/{person['id']}", json={"pickup_at": None})
    assert client.get(f"/api/items/{item['id']}/inquiries").json()[0]["status"] == "waiting"
    assert client.get("/api/schedule").json() == []


def test_interested_people_get_their_own_count_and_keep_their_place_in_line(client, item):
    first = ask(client, item["id"], "First", "2026-11-21T10:00:00")
    second = ask(client, item["id"], "Second", "2026-11-21T11:00:00")
    ask(client, item["id"], "Third", "2026-11-21T12:00:00")
    got = client.patch(f"/api/inquiries/{second['id']}", json={"status": "interested"})
    assert got.status_code == 200 and got.json()["status"] == "interested"
    summary = client.get("/api/items").json()[0]
    assert (summary["total"], summary["interested"], summary["waiting"], summary["scheduled"]) == (3, 1, 2, 0)
    people = client.get(f"/api/items/{item['id']}/inquiries").json()
    assert [(p["buyer_name"], p["position"]) for p in people] == [("First", 1), ("Second", 2), ("Third", 3)]  # first to ask still goes first
    assert client.patch(f"/api/inquiries/{first['id']}", json={"status": "keen"}).status_code == 422  # still only the known statuses


def test_a_pickup_time_schedules_an_interested_person_too(client, item):
    person = ask(client, item["id"], "Keen", "2026-11-22T09:52:00")
    client.patch(f"/api/inquiries/{person['id']}", json={"status": "interested"})
    client.patch(f"/api/inquiries/{person['id']}", json={"pickup_at": "2026-11-28T15:00:00"})
    assert client.get(f"/api/items/{item['id']}/inquiries").json()[0]["status"] == "scheduled"
    assert [p["buyer_name"] for p in client.get("/api/schedule").json()] == ["Keen"]


def test_the_page_offers_interested_and_counts_it_as_still_in_line():
    from pathlib import Path

    static = Path(__file__).resolve().parent.parent / "static"
    common = (static / "common.js").read_text()
    assert 'interested: "Interested"' in common
    assert 'const IN_LINE = ["waiting", "interested", "scheduled"]' in common
    app_js = (static / "app.js").read_text()
    assert "IN_LINE.includes(p.status)" in app_js and "item.interested" in app_js


def test_schedule_is_soonest_first_and_names_the_item(client, item):
    a = ask(client, item["id"], "Later", "2026-11-21T10:00:00")
    b = ask(client, item["id"], "Sooner", "2026-11-22T10:00:00")
    client.patch(f"/api/inquiries/{a['id']}", json={"pickup_at": "2026-11-29T12:00:00"})
    client.patch(f"/api/inquiries/{b['id']}", json={"pickup_at": "2026-11-28T12:00:00"})
    rows = client.get("/api/schedule").json()
    assert [r["buyer_name"] for r in rows] == ["Sooner", "Later"]
    assert rows[0]["item_title"] == "Wayfair L-Shaped Desk" and rows[0]["item_price"] == 35


def test_picked_up_people_leave_the_schedule(client, item):
    person = ask(client, item["id"], "Done", "2026-11-21T10:00:00")
    client.patch(f"/api/inquiries/{person['id']}", json={"pickup_at": "2026-11-28T12:00:00"})
    client.patch(f"/api/inquiries/{person['id']}", json={"status": "picked_up"})
    assert client.get("/api/schedule").json() == []


def test_a_required_field_cannot_be_blanked_but_an_optional_one_can(client, item):
    person = ask(client, item["id"], "Ruben", "2026-11-22T19:17:00", offer=40, note="asked twice")
    client.patch(f"/api/inquiries/{person['id']}", json={"offer": None, "note": None, "status": None})
    got = client.get(f"/api/items/{item['id']}/inquiries").json()[0]
    assert got["offer"] is None and got["note"] is None and got["status"] == "waiting"


def test_deleting_an_item_deletes_its_buyers(client, item):
    person = ask(client, item["id"], "Gone", "2026-11-21T10:00:00")
    assert client.delete(f"/api/items/{item['id']}").status_code == 204
    assert client.get("/api/items").json() == []
    assert client.patch(f"/api/inquiries/{person['id']}", json={"note": "x"}).status_code == 404


def test_unknown_ids_are_404(client):
    assert client.get("/api/items/999/inquiries").status_code == 404
    assert client.patch("/api/items/999", json={"title": "x"}).status_code == 404
    assert client.delete("/api/inquiries/999").status_code == 404


def test_items_are_listed_active_first_then_by_how_many_asked(client):
    sold = client.post("/api/items", json={"title": "Sold thing", "status": "sold"}).json()
    quiet = client.post("/api/items", json={"title": "Quiet", "asking_price": 5}).json()
    busy = client.post("/api/items", json={"title": "Busy", "asking_price": 5}).json()
    ask(client, busy["id"], "A", "2026-11-21T10:00:00")
    ask(client, sold["id"], "B", "2026-11-21T10:00:00")
    assert [i["title"] for i in client.get("/api/items").json()] == ["Busy", "Quiet", "Sold thing"]
    assert quiet["status"] == "active"


def test_validation_rejects_a_negative_price_and_an_unknown_status(client, item):
    assert client.post("/api/items", json={"title": "x", "asking_price": -1}).status_code == 422
    assert client.patch(f"/api/items/{item['id']}", json={"status": "lost"}).status_code == 422
    person = ask(client, item["id"], "A", "2026-11-21T10:00:00")
    assert client.patch(f"/api/inquiries/{person['id']}", json={"status": "winner"}).status_code == 422
