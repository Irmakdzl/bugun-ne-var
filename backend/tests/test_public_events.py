from app.services.public_events_service import extract_json_ld, map_category, parse_datetime


def test_parse_datetime_with_time():
    assert parse_datetime("2026-12-02 16:30:00") == ("2026-12-02", "16:30")


def test_parse_datetime_without_time():
    assert parse_datetime("2026-12-03T00:00:00") == ("2026-12-03", None)


def test_map_category_from_turkish_text():
    assert map_category("Atölye & Eğitim") == "Atölye"
    assert map_category("Konser") == "Konser"
    assert map_category(" Bilinmiyor ") == "Diğer"


def test_extract_json_ld_decodes_escaped_values():
    source = r'<script>{"startDate":"2026-12-02 16:30:00","image":"https:\/\/x.test\/a.jpg"}</script>'
    assert extract_json_ld(source, "startDate") == "2026-12-02 16:30:00"
    assert extract_json_ld(source, "image") == "https://x.test/a.jpg"
