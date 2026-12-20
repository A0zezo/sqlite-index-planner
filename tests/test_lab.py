import sqlite3

import pytest

from indexlab import build_table, explain, time_query

ROWS = [(city, kind, index, index * 1.5)
        for index, (city, kind) in enumerate(
            [("cairo", "view") if index % 3 else ("alexandria", "click") for index in range(300)])]


@pytest.fixture()
def db():
    connection = sqlite3.connect(":memory:")
    build_table(connection, ROWS)
    return connection


def test_table_is_filled(db):
    assert db.execute("SELECT count(*) FROM events").fetchone()[0] == 300


def test_results_are_identical_with_and_without_index(db):
    sql = "SELECT id, value FROM events WHERE city = ? ORDER BY ts"
    without = db.execute(sql, ("cairo",)).fetchall()
    db.execute("CREATE INDEX idx_city ON events(city)")
    with_index = db.execute(sql, ("cairo",)).fetchall()
    assert without == with_index


def test_plan_mentions_the_index_once_it_exists(db):
    sql = "SELECT id FROM events WHERE city = ?"
    before = explain(db, sql, ("cairo",))
    db.execute("CREATE INDEX idx_city ON events(city)")
    after = explain(db, sql, ("cairo",))
    assert "INDEX" not in before.upper() or "idx_city" not in before
    assert "idx_city" in after


def test_covering_index_changes_the_plan(db):
    db.execute("CREATE INDEX idx_city_ts ON events(city, ts)")
    plan = explain(db, "SELECT ts FROM events WHERE city = ?", ("cairo",))
    assert "idx_city_ts" in plan


def test_time_query_returns_a_number(db):
    elapsed = time_query(db, "SELECT count(*) FROM events", repeats=3)
    assert elapsed >= 0


def test_validation(db):
    with pytest.raises(ValueError):
        time_query(db, "SELECT 1", repeats=0)
