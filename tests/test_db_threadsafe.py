"""Параллельный доступ к одному SQLite-соединению из пула потоков.

Регрессия: planner отдавал 500 (sqlite3.InterfaceError: bad parameter
or other API misuse), когда страница одновременно грузила ленту,
календарь и привычки.
"""

from concurrent.futures import ThreadPoolExecutor

from core.db import connect


def test_locked_connection_concurrent_reads_writes(tmp_path):
    conn = connect(tmp_path / "t.db")
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v INTEGER)")
    conn.commit()

    def work(i: int) -> int:
        cur = conn.execute("INSERT INTO t (v) VALUES (?)", (i,))
        conn.commit()
        rows = conn.execute("SELECT v FROM t WHERE v <= ?", (i,)).fetchall()
        assert cur.lastrowid > 0
        return len(rows)

    with ThreadPoolExecutor(16) as ex:
        list(ex.map(work, range(400)))
    assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 400


def test_locked_connection_transaction_and_cursor_api(tmp_path):
    conn = connect(tmp_path / "t.db")
    with conn:
        conn.execute("CREATE TABLE t (v)")
        conn.executemany("INSERT INTO t VALUES (?)", [(1,), (2,), (3,)])
    cur = conn.execute("SELECT v FROM t ORDER BY v")
    assert cur.fetchone()[0] == 1
    assert [r[0] for r in cur] == [2, 3]
    assert cur.fetchone() is None


def test_planner_parallel_page_load(tmp_path):
    from fastapi.testclient import TestClient
    from apps.planner.app import create_app

    with TestClient(create_app(data_dir=tmp_path)) as c:
        urls = ["/api/events/upcoming?hours=72", "/api/calendar/stats?days=7",
                "/api/habits", "/api/calendar/freeslots", "/api/profile",
                "/api/adaptation", "/api/fun"] * 15
        with ThreadPoolExecutor(12) as ex:
            codes = list(ex.map(lambda u: c.get(u).status_code, urls))
    assert codes.count(200) == len(codes), codes
