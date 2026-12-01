"""Export real Ticketmaster events as a static JSON file for GitHub Pages.

Runs in GitHub Actions where TICKETMASTER_API_KEY is a repository secret;
the key is never written to the repository or the browser bundle.
"""

import asyncio
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.public_events_service import fetch_public_events  # noqa: E402
from app.services.ticketmaster_service import fetch_ticketmaster_events  # noqa: E402

CITIES = ["İstanbul", "Ankara", "İzmir", "Eskişehir", "Antalya", "Bursa"]
OUTPUT = Path(__file__).resolve().parents[2] / "frontend" / "public" / "events.json"


def json_safe(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


async def main() -> None:
    items: list[dict] = []
    errors: list[str] = []

    for city in CITIES:
        result = await fetch_ticketmaster_events(city=city, size=50)
        error = result.get("error")
        if error:
            errors.append(f"{city}: {error}")
            continue
        items.extend(result.get("events") or [])

    # Official, key-free sources keep the site useful even without a
    # Ticketmaster secret. They are free forever and need no account.
    public = await fetch_public_events()
    items.extend(public.get("items") or [])
    errors.extend(public.get("errors") or [])

    seen: set[tuple[str, str]] = set()
    unique: list[dict] = []
    for event in items:
        key = (str(event.get("external_id")), str(event.get("source")))
        if key in seen:
            continue
        seen.add(key)
        unique.append(event)

    def sort_date(event: dict) -> str:
        value = event.get("date")
        return value.isoformat() if hasattr(value, "isoformat") else str(value or "9999-12-31")

    unique.sort(key=lambda e: (sort_date(e), e.get("time") or ""))
    for index, event in enumerate(unique, start=1):
        event["id"] = index

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "Ticketmaster Discovery API v2",
        "cities": CITIES,
        "items": [{key: json_safe(value) for key, value in event.items()} for event in unique],
    }
    if errors:
        payload["errors"] = errors
        if not unique:
            payload["error"] = (
                "TICKETMASTER_API_KEY yapılandırılmamış veya API şu anda yanıt vermiyor. "
                "Etkinlikler yayınlandığında yeniden görünecek."
            )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(unique)} events to {OUTPUT}")
    if errors:
        print("Upstream warnings: " + " | ".join(errors))


if __name__ == "__main__":
    asyncio.run(main())
