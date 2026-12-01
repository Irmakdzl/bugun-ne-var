from datetime import date, timedelta

from app.models.event import Event
from app.services.ticketmaster_service import _normalize_event
from tests.conftest import auth_headers

TODAY = date.today()


def _seed(db, **overrides):
    data = dict(
        external_id="seed-" + str(db.query(Event).count() + 1),
        source="ticketmaster",
        title="Jazz Gecesi",
        description="Canlı jazz",
        category="Konser",
        city="İstanbul",
        venue="Harbiye",
        address="Harbiye Cad.",
        date=TODAY,
        time="20:00",
        price="Ücretsiz",
        is_free=True,
        image_url="https://example.com/i.jpg",
        latitude=41.0,
        longitude=29.0,
        source_url="https://example.com/e",
    )
    data.update(overrides)
    event = Event(**data)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def test_event_filters_sorting_and_pagination(client, db):
    e1 = _seed(db)
    _seed(db, external_id="seed-2", title="Hamlet", description="Sahne oyunu", category="Tiyatro",
          date=TODAY + timedelta(days=3), is_free=False, price="250 TRY", venue="Tiyatro Salonu")
    _seed(db, external_id="seed-3", title="Rock Festivali", description="Rock konseri", category="Konser",
          city="Ankara", date=TODAY + timedelta(days=10), is_free=True, price="Ücretsiz")

    assert client.get("/api/events", params={"city": "İstanbul"}).json()["total"] == 2
    assert client.get("/api/events", params={"city": "Istanbul"}).json()["total"] == 2
    assert client.get("/api/events", params={"category": "Konser"}).json()["total"] == 2
    assert client.get("/api/events", params={"q": "jazz"}).json()["total"] == 1
    assert client.get("/api/events", params={"is_free": "true"}).json()["total"] == 2
    assert client.get("/api/events", params={"period": "today"}).json()["total"] == 1
    assert client.get("/api/events", params={"period": "week"}).json()["total"] == 2
    assert client.get("/api/events", params={"date_from": str(TODAY + timedelta(days=3)),
                                              "date_to": str(TODAY + timedelta(days=3))}).json()["total"] == 1

    asc = client.get("/api/events", params={"sort": "title_asc"}).json()["items"]
    assert [e["title"] for e in asc] == ["Hamlet", "Jazz Gecesi", "Rock Festivali"]

    desc = client.get("/api/events", params={"sort": "date_desc"}).json()["items"]
    assert desc[0]["title"] == "Rock Festivali"

    page2 = client.get("/api/events", params={"page": 2, "page_size": 2}).json()
    assert len(page2["items"]) == 1

    detail = client.get(f"/api/events/{e1.id}")
    assert detail.status_code == 200
    assert detail.json()["title"] == "Jazz Gecesi"
    assert client.get("/api/events/999999").status_code == 404


def test_favorite_flag_is_scoped_to_user(client, db):
    e1 = _seed(db)
    _seed(db, external_id="seed-2", title="Hamlet", category="Tiyatro",
          date=TODAY + timedelta(days=2), is_free=False)

    headers_a = auth_headers(client, "a@example.com", "User A")
    headers_b = auth_headers(client, "b@example.com", "User B")

    assert client.post(f"/api/favorites/{e1.id}", headers=headers_a).status_code == 200

    list_a = client.get("/api/favorites", headers=headers_a).json()
    list_b = client.get("/api/favorites", headers=headers_b).json()
    assert [e["id"] for e in list_a] == [e1.id]
    assert list_b == []

    flagged = client.get("/api/events", params={"city": "İstanbul"}, headers=headers_a).json()["items"]
    assert next(e for e in flagged if e["id"] == e1.id)["is_favorite"] is True

    assert client.delete(f"/api/favorites/{e1.id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/favorites/{e1.id}", headers=headers_a).status_code == 200
    assert client.get("/api/favorites", headers=headers_a).json() == []


def test_saved_events_and_profile_counts(client, db):
    e1 = _seed(db)
    headers = auth_headers(client)
    assert client.post(f"/api/my-events/{e1.id}", headers=headers).status_code == 200
    assert client.post(f"/api/favorites/{e1.id}", headers=headers).status_code == 200

    profile = client.get("/api/profile", headers=headers).json()
    assert profile["favorites_count"] == 1
    assert profile["saved_events_count"] == 1
    assert len(client.get("/api/my-events", headers=headers).json()) == 1

    assert client.delete(f"/api/my-events/{e1.id}", headers=headers).status_code == 200
    assert client.get("/api/profile", headers=headers).json()["saved_events_count"] == 0


def test_ticketmaster_payload_normalization():
    raw = {
        "id": "tm-abc",
        "name": "Ücretsiz Sokak Konseri",
        "info": "Ücretsiz etkinlik, herkes davetli.",
        "dates": {"start": {"localDate": str(TODAY), "localTime": "19:30:00"}},
        "_embedded": {"venues": [{
            "name": "Sirinyer",
            "city": {"name": "İzmir"},
            "address": {"line1": "Bir sokak no:1"},
            "location": {"latitude": "38.4", "longitude": "27.1"},
        }]},
        "classifications": [{"segment": {"name": "Music"}, "genre": {"name": "Rock"}}],
        "images": [{"url": "https://example.com/img.jpg", "ratio": "16_9", "width": 800}],
        "url": "https://example.com/event",
    }
    n = _normalize_event(raw)
    assert n["title"] == "Ücretsiz Sokak Konseri"
    assert n["category"] == "Konser"
    assert n["city"] == "İzmir"
    assert n["is_free"] is True
    assert n["price"] == "Ücretsiz"
    assert n["time"] == "19:30"
    assert n["latitude"] == 38.4
    assert n["longitude"] == 27.1
    assert n["source_url"] == "https://example.com/event"

    # City-centre fallback when the upstream payload has no coordinates.
    raw_no_coords = dict(raw)
    raw_no_coords["_embedded"] = {"venues": [{"name": "Salon", "city": {"name": "Ankara"}, "address": {}}]}
    n2 = _normalize_event(raw_no_coords)
    assert (n2["latitude"], n2["longitude"]) == (39.9334, 32.8597)
    assert "şehir merkezi" in n2["address"]


def test_events_sync_from_mocked_ticketmaster_and_cache(client, monkeypatch):
    calls = []

    async def fake_fetch(city=None, keyword=None, size=50):
        calls.append((city, keyword, size))
        return {
            "events": [{
                "external_id": "tm-mock-1",
                "source": "ticketmaster",
                "title": "Mock Konser",
                "description": "API'den dönüşüm testi",
                "category": "Konser",
                "city": "İstanbul",
                "venue": "Harbiye",
                "address": "Harbiye Cad.",
                "date": TODAY,
                "time": "21:00",
                "price": "Ücretsiz",
                "is_free": True,
                "image_url": "https://example.com/i.jpg",
                "latitude": 41.0,
                "longitude": 29.0,
                "source_url": "https://example.com/mock",
            }],
            "error": None,
        }

    monkeypatch.setattr("app.services.ticketmaster_service.fetch_ticketmaster_events", fake_fetch)

    first = client.get("/api/events", params={"city": "İstanbul"})
    assert first.status_code == 200
    assert first.json()["total"] == 1
    assert first.json()["items"][0]["title"] == "Mock Konser"

    second = client.get("/api/events", params={"city": "İstanbul"})
    assert second.status_code == 200
    assert len(calls) == 1  # cache prevented a second upstream request


def test_missing_api_key_returns_friendly_error(client):
    r = client.get("/api/events", params={"city": "İstanbul"})
    assert r.status_code == 503
    assert "TICKETMASTER_API_KEY" in r.json()["detail"]
