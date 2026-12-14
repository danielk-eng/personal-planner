"""Отметка привычки относится к выбранному дню (UI-селектор дня)."""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from apps.planner.app import create_app


def _client(tmp_path):
    return TestClient(create_app(data_dir=tmp_path))


def test_mark_selected_day_and_view_it(tmp_path):
    with _client(tmp_path) as c:
        hid = c.post("/api/habits", json={"name": "Чтение",
                                          "schedule": {"type": "daily"}}
                     ).json()["id"]
        y = (date.today() - timedelta(days=1)).isoformat()
        assert c.post(f"/api/habits/{hid}/mark",
                      json={"day": y, "done": True}).status_code == 200
        h_y = next(h for h in c.get(f"/api/habits?day={y}").json()["habits"]
                   if h["id"] == hid)
        assert h_y["day"] == y and h_y["day_done"] is True
        h_t = next(h for h in c.get("/api/habits").json()["habits"]
                   if h["id"] == hid)
        # сегодня не отмечено — отметка вчера не «протекает» в сегодня
        assert h_t["day_done"] is False and h_t["today_done"] is False
        # снятие отметки за выбранный день
        c.post(f"/api/habits/{hid}/mark", json={"day": y, "done": False})
        h_y = next(h for h in c.get(f"/api/habits?day={y}").json()["habits"]
                   if h["id"] == hid)
        assert h_y["day_done"] is False


def test_future_mark_rejected_and_bad_day(tmp_path):
    with _client(tmp_path) as c:
        hid = c.post("/api/habits", json={"name": "Бег",
                                          "schedule": {"type": "daily"}}
                     ).json()["id"]
        tmr = (date.today() + timedelta(days=1)).isoformat()
        r = c.post(f"/api/habits/{hid}/mark", json={"day": tmr, "done": True})
        assert r.status_code == 422 and "будущ" in r.json()["detail"]
        assert c.get("/api/habits?day=2026-13-40").status_code == 422


def test_duplicate_habit_name_rejected(tmp_path):
    with _client(tmp_path) as c:
        assert c.post("/api/habits", json={"name": "Йога",
                      "schedule": {"type": "daily"}}).status_code == 200
        r = c.post("/api/habits", json={"name": "  йога ",
                   "schedule": {"type": "daily"}})
        assert r.status_code == 409 and "уже есть" in r.json()["detail"]
