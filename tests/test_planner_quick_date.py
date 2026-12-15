"""Фраза без даты и времени не создаёт событие молча."""

from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient

from apps.planner.app import create_app


def _client(tmp_path):
    return TestClient(create_app(tmp_path / "data"))


def test_phrase_without_date_asks_when(tmp_path):
    c = _client(tmp_path)
    before = c.get("/api/events/upcoming?hours=240").json()["events"]
    r = c.post("/api/events/quick", json={"text": "абракадабра без даты"})
    assert r.status_code == 200
    j = r.json()
    assert j["needs_date"] is True
    assert "Не нашёл дату" in j["message"]
    assert [o["label"] for o in j["options"]] == ["сегодня", "завтра", "выбрать дату"]
    after = c.get("/api/events/upcoming?hours=240").json()["events"]
    assert len(after) == len(before)


def test_confirm_tomorrow_creates_event(tmp_path):
    c = _client(tmp_path)
    r = c.post("/api/events/quick",
               json={"text": "встреча с Петей", "confirm_day": "tomorrow"})
    assert r.status_code == 200
    ev = r.json()["event"]
    assert r.json()["parsed_by"] == "confirmed"
    assert datetime.fromtimestamp(ev["start_ts"]).date() == date.today() + timedelta(days=1)


def test_meaningless_text_rejected(tmp_path):
    c = _client(tmp_path)
    r = c.post("/api/events/quick", json={"text": "??? !!!"})
    assert r.status_code == 422
    assert "Не похоже на событие" in r.json()["detail"]


def test_explicit_date_still_created(tmp_path):
    c = _client(tmp_path)
    r = c.post("/api/events/quick", json={"text": "завтра в 15:00 встреча с Петей"})
    assert r.status_code == 200
    assert r.json()["ok"] is True
    assert datetime.fromtimestamp(r.json()["event"]["start_ts"]).hour == 15


def test_confirmed_event_defaults_to_nine(tmp_path):
    c = _client(tmp_path)
    r = c.post("/api/events/quick",
               json={"text": "абракадабра без даты", "confirm_day": "tomorrow"})
    assert r.status_code == 200
    ev = r.json()["event"]
    assert datetime.fromtimestamp(ev["start_ts"]).hour == 9
    assert "без даты" not in ev["title"]
