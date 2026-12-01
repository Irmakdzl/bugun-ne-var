"""Key-free, permanently-free public event sources.

These are official open data / public WordPress endpoints. They are fetched
during the GitHub Actions build, so no API key or browser secret is needed.
"""

import asyncio
import html
import json
import re
from datetime import date, datetime

import httpx

ISTANBUL_API = "https://kultur.istanbul/wp-json/wp/v2/event_listing"
BURSA_API = "https://bapi.bursa.bel.tr/apigateway/acikveri/etkinlik"
IZMIR_API = "https://acikveriwapi.izmir.bel.tr/KulturSanat/EtkinlikleriGetir"
IZMIR_DATASET = "https://acikveri.bizizmir.com/tr/dataset/kultur-sanat-etkinlikleri"
ANKARA_API = "https://kultursanat.ankara.bel.tr/"
ANTALYA_PAGE = "https://www.antalya.bel.tr/tr/etkinlikler"
ANTALYA_DATA = "https://www.antalya.bel.tr/tr/seolink/VueData/GetVueData"

CITY_CENTERS = {
    "İstanbul": (41.0082, 28.9784),
    "Bursa": (40.1885, 29.0610),
    "İzmir": (38.4237, 27.1428),
    "Ankara": (39.9334, 32.8597),
    "Antalya": (36.8969, 30.7133),
}

CATEGORY_RULES = [
    ("konser", "Konser"), ("müzik", "Konser"), ("caz", "Konser"),
    ("tiyatro", "Tiyatro"), ("sergi", "Sergi"), ("sinema", "Sinema"),
    ("festival", "Festival"), ("şenlik", "Festival"),
    ("atölye", "Atölye"), ("eğitim", "Atölye"), ("workshop", "Atölye"),
    ("söyleşi", "Söyleşi"), ("konferans", "Söyleşi"), ("panel", "Söyleşi"),
    ("spor", "Spor"), ("çocuk", "Atölye"),
]

HEADERS = {"User-Agent": "BugunNeVar/1.0 (+https://github.com/Irmakdzl/bugun-ne-var)"}


def clean_text(value: str | None, limit: int = 700) -> str:
    if not value:
        return ""
    text = html.unescape(re.sub(r"<[^>]+>", " ", str(value)))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def map_category(value: str | None) -> str:
    text = (value or "").casefold()
    for needle, mapped in CATEGORY_RULES:
        if needle in text:
            return mapped
    return "Diğer"


def parse_datetime(value: str | None) -> tuple[str | None, str | None]:
    if not value:
        return None, None
    text = str(value).strip().replace("T", " ")
    try:
        dt = datetime.fromisoformat(text[:19])
    except ValueError:
        match = re.search(r"(\d{4})-(\d{2})-(\d{2})", text)
        if not match:
            return None, None
        dt = datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    time_value = dt.strftime("%H:%M") if (dt.hour or dt.minute) else None
    return dt.date().isoformat(), time_value


def parse_turkish_datetime(value: str | None) -> tuple[str | None, str | None]:
    """Parse ``DD.MM.YYYY HH:MM`` strings used by municipal portals."""
    if not value:
        return None, None
    match = re.search(r"(\d{2})\.(\d{2})\.(\d{4})\s*(\d{2}):(\d{2})?", str(value))
    if not match:
        return None, None
    day, month, year, hour, minute = match.groups()
    return f"{year}-{month}-{day}", f"{hour}:{minute or '00'}"


def parse_compact_datetime(value: str | None) -> tuple[str | None, str | None]:
    """Parse ``YYYYMMDDHHMM`` strings used by the Antalya municipality API."""
    match = re.fullmatch(r"(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})", str(value or ""))
    if not match:
        return None, None
    year, month, day, hour, minute = match.groups()
    return f"{year}-{month}-{day}", f"{hour}:{minute}"


def extract_json_ld(html_text: str, field: str) -> str | None:
    match = re.search(rf'"{re.escape(field)}"\s*:\s*"((?:[^"\\]|\\.)*)"', html_text or "")
    if not match:
        return None
    raw = match.group(1)
    try:
        return json.loads(f'"{raw}"')
    except (ValueError, TypeError):
        return raw.replace("\\/", "/")


def base_event(*, external_id: str, source: str, title: str, city: str, category: str,
               description: str = "", venue: str = "", address: str = "",
               event_date: str | None = None, event_time: str | None = None,
               price: str = "", is_free: bool = False, image_url: str | None = None,
               latitude: float | None = None, longitude: float | None = None,
               source_url: str | None = None) -> dict:
    if latitude is None or longitude is None:
        latitude, longitude = CITY_CENTERS.get(city, (41.0082, 28.9784))
    return {
        "external_id": external_id,
        "source": source,
        "title": clean_text(title, 180) or "Etkinlik",
        "description": clean_text(description),
        "category": map_category(category) if category else "Diğer",
        "city": city,
        "venue": clean_text(venue, 120),
        "address": clean_text(address, 180),
        "date": event_date,
        "time": event_time,
        "price": clean_text(price, 60),
        "is_free": bool(is_free),
        "image_url": image_url or None,
        "latitude": latitude,
        "longitude": longitude,
        "source_url": source_url or None,
    }


async def _fetch_istanbul(client: httpx.AsyncClient, limit: int) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    response = await client.get(ISTANBUL_API, params={
        "per_page": limit, "_embed": "wp:term", "orderby": "date", "order": "desc",
    })
    response.raise_for_status()
    posts = response.json()

    sem = asyncio.Semaphore(6)

    async def detail(post: dict) -> dict | None:
        link = post.get("link") or ""
        start_date, start_time = None, None
        image_url = None
        location_address = ""
        if link:
            async with sem:
                page = await client.get(link)
            if page.is_success:
                start_date, start_time = parse_datetime(extract_json_ld(page.text, "startDate"))
                image_url = extract_json_ld(page.text, "image")
                location_address = extract_json_ld(page.text, "address") or ""
        if not start_date:
            # The post date is not the event date; skip undated entries rather
            # than showing wrong information.
            return None

        term_groups = (post.get("_embed") or {}).get("wp:term") or []
        venue = ""
        types: list[str] = []
        if term_groups:
            venue = clean_text((term_groups[0][0].get("name") if term_groups[0] else ""), 120)
            for term in term_groups[1] if len(term_groups) > 1 else []:
                types.append(html.unescape(term.get("name") or ""))
        if not image_url:
            media = (post.get("_embed") or {}).get("wp:featuredmedia") or []
            if media:
                image_url = media[0].get("source_url")
        venue = venue or location_address
        title = html.unescape((post.get("title") or {}).get("rendered") or "")
        description = (post.get("content") or {}).get("rendered") or ""
        plain_description = clean_text(description, 3000)
        is_free = any("ücretsiz" in t.casefold() for t in types) or "ücretsiz" in plain_description.casefold()
        category_value = next((t for t in types if "ücretsiz" not in t.casefold()), "")
        category = map_category(category_value)
        if category == "Diğer":
            category = map_category(f"{title} {plain_description[:400]}")

        return base_event(
            external_id=f"kultur-istanbul-{post.get('id')}",
            source="Kültür İstanbul",
            title=title,
            city="İstanbul",
            category=category,
            description=description,
            venue=venue,
            address=location_address or venue,
            event_date=start_date,
            event_time=start_time,
            price="Ücretsiz" if is_free else "",
            is_free=is_free,
            image_url=image_url,
            source_url=link,
        )

    results = await asyncio.gather(*(detail(post) for post in posts), return_exceptions=True)
    items: list[dict] = []
    for result in results:
        if isinstance(result, Exception):
            errors.append(f"Kültür İstanbul detay: {type(result).__name__}")
        elif result:
            items.append(result)
    return items, errors


async def _fetch_bursa(client: httpx.AsyncClient) -> tuple[list[dict], list[str]]:
    response = await client.get(BURSA_API)
    response.raise_for_status()
    rows = response.json()
    items: list[dict] = []
    for row in rows if isinstance(rows, list) else []:
        event_date, event_time = parse_datetime(row.get("tarih_baslama"))
        if not event_date:
            continue
        items.append(base_event(
            external_id=f"bursa-acikveri-{row.get('id')}",
            source="Bursa Açık Veri",
            title=row.get("adi") or "",
            city="Bursa",
            category=row.get("kategori") or "Diğer",
            description=row.get("icerik") or "",
            venue=row.get("mekan") or row.get("diger_mekan") or "",
            address=row.get("diger_mekan") or row.get("mekan") or "",
            event_date=event_date,
            event_time=event_time,
            image_url=row.get("foto_url"),
            latitude=row.get("latitude"),
            longitude=row.get("longitude"),
            source_url=row.get("link"),
        ))
    return items, []


async def _fetch_izmir(client: httpx.AsyncClient) -> tuple[list[dict], list[str]]:
    response = await client.get(IZMIR_API)
    response.raise_for_status()
    rows = response.json()
    items: list[dict] = []
    for row in rows if isinstance(rows, list) else []:
        start_date, start_time = parse_datetime(row.get("sonrakiSeansBaslangic"))
        end_date, _ = parse_datetime(row.get("sonrakiSeansBitis"))
        if not start_date or (end_date and end_date < date.today().isoformat()):
            continue
        categories = [t.get("ad") for t in (row.get("kategoriler") or []) if isinstance(t, dict)]
        types = [t.get("ad") for t in (row.get("turler") or []) if isinstance(t, dict)]
        description = clean_text(row.get("aciklama") or row.get("kisaAciklama") or "", 3000)
        if end_date:
            description = f"{description} Etkinlik tarihi: {start_date} - {end_date}.".strip()
        event = base_event(
            external_id=f"izmir-acikveri-{row.get('id')}",
            source="İzmir Açık Veri",
            title=row.get("ad") or "",
            city="İzmir",
            category=(categories + types)[0] if (categories or types) else "Diğer",
            description=description,
            venue="",
            address="İzmir",
            event_date=start_date,
            event_time=start_time,
            image_url=row.get("gorselUrl"),
            source_url=IZMIR_DATASET,
        )
        event["_valid_until"] = end_date or start_date
        event["_sort_date"] = max(start_date, date.today().isoformat())
        items.append(event)
    return items, []


async def _fetch_ankara(client: httpx.AsyncClient) -> tuple[list[dict], list[str]]:
    response = await client.get(ANKARA_API)
    response.raise_for_status()
    page = response.text
    today = date.today().isoformat()
    items: list[dict] = []

    for block in re.split(r'<div class="swiper-slide">', page)[1:]:
        title_match = re.search(r'class="main-slider__title"[^>]*>\s*(.*?)\s*</h2>', block, re.S)
        date_match = re.search(r'class="icon-clock"[\s\S]*?<p>\s*(.*?)\s*</p>', block, re.S)
        if not title_match or not date_match:
            continue
        title = clean_text(title_match.group(1), 180)
        event_date, event_time = parse_turkish_datetime(clean_text(date_match.group(1), 80))
        if not event_date or event_date < today:
            continue

        description_match = re.search(r'class="main-slider__text">\s*(.*?)\s*</p>', block, re.S)
        address_match = re.search(r'class="main-slider__address"[\s\S]*?<p>\s*(.*?)\s*</p>', block, re.S)
        address = clean_text(address_match.group(1), 180) if address_match else "Ankara"
        venue = address.rsplit(",", 1)[0].strip() if "," in address else address

        link = ""
        anchor = re.search(r'<a\s+([^>]*class="[^"]*main-slider__btn[^"]*"[^>]*)>', block)
        if anchor:
            href = re.search(r'href="([^"]+)"', anchor.group(1))
            link = href.group(1) if href else ""
        image = ""
        image_match = re.search(r'class="main-slider__img-inner">\s*<img\s+src="([^"]+)"', block, re.S)
        if image_match:
            image = image_match.group(1)
            if image.startswith("/"):
                image = f"https://kultursanat.ankara.bel.tr{image}"

        description = clean_text(description_match.group(1), 3000) if description_match else ""
        category = map_category(f"{title} {description[:400]}")
        slug = link.rstrip("/").split("/")[-1] if link else re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        items.append(base_event(
            external_id=f"ankara-kultursanat-{slug}",
            source="Ankara Kültür Sanat",
            title=title,
            city="Ankara",
            category=category,
            description=description,
            venue=venue,
            address=address,
            event_date=event_date,
            event_time=event_time,
            image_url=image or None,
            source_url=link or ANKARA_API,
        ))
    return items, []


async def _fetch_antalya(client: httpx.AsyncClient) -> tuple[list[dict], list[str]]:
    browser_headers = {"User-Agent": "Mozilla/5.0 (compatible; BugunNeVar/1.0)"}
    page = await client.get(ANTALYA_PAGE, headers=browser_headers)
    page.raise_for_status()
    token_match = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', page.text)
    if not token_match:
        return [], ["Antalya: doğrulama token'ı alınamadı"]

    dbfind = json.dumps([
        {"field": "custominclude.finisBroadcasterTime", "wherecluse": "=", "fieldValue": "1", "pageparamsid": "1", "isrequest": "False", "fieldtype": "string"},
        {"field": "custominclude.StartDate", "wherecluse": "sorting", "fieldValue": "Desc", "pageparamsid": "Desc", "isrequest": "False", "fieldtype": "string"},
        {"field": "RowCount", "wherecluse": "=", "fieldValue": "40", "pageparamsid": "40", "isrequest": "false", "fieldtype": "string"},
    ])
    relation = json.dumps([{
        "sourcetable": "6c75f6c0-fc5d-4d4f-9ae8-e96447fe893b",
        "sourcetableField": "_id",
        "destionationtable": "67b4c3fa9b39d48fe84a15d1",
        "destionationtableField": "refetkinlik",
        "destionatiodatalimit": "firstdata",
        "isnulloremptycontrol": False,
    }])
    projection = "custominclude.StartDate,baslik,fiyat,gorsel,refetkinliktipi,duzenleyen,SeoLink,custominclude.EndDate,custominclude._id"
    data = {
        "__RequestVerificationToken": token_match.group(1),
        "colllection": "6c75f6c0-fc5d-4d4f-9ae8-e96447fe893b",
        "lang": "1",
        "dateformat": "",
        "dbfind": dbfind,
        "pageid": "67863dad3206e6473c59e30f",
        "requestquery": "{}",
        "collectiontype": "0",
        "relationcollection": relation,
        "collectionfunction": "",
        "seolink": "etkinlikler",
        "sourcetablerefcombobox": "",
        "destinationtablerefcombobox": "",
        "tablerefselectprojectionfield": projection,
        "isexitingcontrolrequest": "false",
    }
    response = await client.post(
        ANTALYA_DATA,
        data=data,
        headers={**browser_headers, "X-Requested-With": "XMLHttpRequest", "Referer": ANTALYA_PAGE},
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("issuccess"):
        return [], ["Antalya: API yanıtı başarısız"]
    rows = json.loads(payload.get("data") or "[]")

    today = date.today().isoformat()
    items: list[dict] = []
    for row in rows if isinstance(rows, list) else []:
        session = row.get("custominclude") or {}
        start_date, start_time = parse_compact_datetime(session.get("StartDate"))
        end_date, _ = parse_compact_datetime(session.get("EndDate"))
        if not start_date or (end_date and end_date < today):
            continue
        title = row.get("baslik") or ""
        organizer = clean_text(row.get("duzenleyen"), 120)
        description = f"{organizer} tarafından düzenlenen etkinlik." if organizer else ""
        if end_date:
            description = f"{description} Etkinlik tarihi: {start_date} - {end_date}.".strip()
        category = map_category(row.get("refetkinliktipi"))
        if category == "Diğer":
            category = map_category(title)
        seo = row.get("SeoLink") or ""
        source_url = ANTALYA_PAGE
        if seo:
            source_url = (
                f"https://www.antalya.bel.tr/tr/etkinlik-detay/{seo}"
                f"?seans={session.get('_id') or ''}&etkinlik={row.get('_id') or ''}"
            )
        event = base_event(
            external_id=f"antalya-belediyesi-{session.get('_id') or row.get('_id')}",
            source="Antalya Büyükşehir Belediyesi",
            title=title,
            city="Antalya",
            category=category,
            description=description,
            venue="",
            address="Antalya",
            event_date=start_date,
            event_time=start_time,
            price=row.get("fiyat") or "",
            image_url=row.get("gorsel"),
            source_url=source_url,
        )
        event["_valid_until"] = end_date or start_date
        event["_sort_date"] = max(start_date, today)
        items.append(event)
    return items, []


async def fetch_public_events(limit_istanbul: int = 40) -> dict:
    """Fetch current events from official sources that need no API key."""
    items: list[dict] = []
    errors: list[str] = []
    async with httpx.AsyncClient(headers=HEADERS, timeout=25, follow_redirects=True) as client:
        for name, fetcher in (("Kültür İstanbul", lambda: _fetch_istanbul(client, limit_istanbul)),
                              ("Ankara Kültür Sanat", lambda: _fetch_ankara(client)),
                              ("Antalya Büyükşehir Belediyesi", lambda: _fetch_antalya(client)),
                              ("İzmir Açık Veri", lambda: _fetch_izmir(client)),
                              ("Bursa Açık Veri", lambda: _fetch_bursa(client))):
            try:
                found, found_errors = await fetcher()
                items.extend(found)
                errors.extend(found_errors)
            except Exception as exc:
                errors.append(f"{name}: {type(exc).__name__}")

    today = date.today().isoformat()
    upcoming = [
        event for event in items
        if event.get("date") and (event["date"] >= today or (event.get("_valid_until") or "") >= today)
    ]
    for event in upcoming:
        event.pop("_valid_until", None)
    upcoming.sort(key=lambda e: (e.pop("_sort_date", None) or e["date"], e.get("time") or ""))

    seen: set[tuple[str, str, str]] = set()
    unique: list[dict] = []
    for event in upcoming:
        key = (event["title"], event["date"], event["city"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(event)

    return {"items": unique, "errors": errors}
