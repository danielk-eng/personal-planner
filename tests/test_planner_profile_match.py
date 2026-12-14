"""Интересы профиля совпадают с начала слова; частичное обновление
профиля не стирает остальные поля."""
from fastapi.testclient import TestClient

from apps.planner.app import create_app


def _client(tmp_path):
    return TestClient(create_app(tmp_path / "data"))


def test_short_interest_does_not_match_inside_word(tmp_path):
    client = _client(tmp_path)
    client.put("/api/profile", json={"birthdate": "1990-06-15",
                                     "interests": ["ии"]})
    arts = client.get("/api/news").json()["articles"]
    for a in arts:
        if a.get("profile_boost"):
            text = (a["title"] + " " + (a.get("summary") or "")).lower()
            import re
            assert re.search(r"(?<!w)ии", text.replace("ё", "е")), text


def test_partial_profile_update_keeps_other_fields(tmp_path):
    client = _client(tmp_path)
    client.put("/api/profile", json={"birthdate": "1990-06-15",
                                     "interests": ["космос"]})
    r = client.put("/api/profile", json={"interests": ["кино"]})
    assert r.status_code == 200
    assert r.json()["birthdate"] == "1990-06-15"
    r = client.put("/api/profile", json={"birthdate": "1991-01-01"})
    assert r.status_code == 200
    assert r.json()["interests"] == ["кино"]
