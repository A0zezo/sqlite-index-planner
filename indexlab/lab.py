"""Measure what an index does to a query in SQLite, and read the planner's own explanation.

The point is to look at both halves: the plan SQLite reports and the wall-clock time. A plan can say
USING INDEX and still be slow, and a query can be fast with no index at all when the table is small or
the scan is over a covering column.
"""
from __future__ import annotations

import sqlite3
import statistics
import time

SCHEMA = """
CREATE TABLE events (
    id INTEGER PRIMARY KEY,
    city TEXT NOT NULL,
    kind TEXT NOT NULL,
    ts INTEGER NOT NULL,
    value REAL NOT NULL
)
"""


def build_table(connection: sqlite3.Connection, rows, table: str = "events") -> int:
    """Create `table` and fill it. Rows are (city, kind, ts, value) tuples."""
    connection.execute(f"DROP TABLE IF EXISTS {table}")
    connection.execute(SCHEMA.replace("events", table))
    payload = list(rows)
    connection.executemany(f"INSERT INTO {table}(city, kind, ts, value) VALUES (?, ?, ?, ?)", payload)
    connection.commit()
    return len(payload)


def explain(connection: sqlite3.Connection, sql: str, params=()) -> str:
    """The planner's detail lines, joined into one string."""
    cursor = connection.execute("EXPLAIN QUERY PLAN " + sql, params)
    return " | ".join(row[-1] for row in cursor.fetchall())


def time_query(connection: sqlite3.Connection, sql: str, params=(), repeats: int = 7) -> float:
    """Median wall-clock milliseconds over `repeats` runs, fetching every row."""
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    timings = []
    for _ in range(repeats):
        start = time.perf_counter()
        connection.execute(sql, params).fetchall()
        timings.append((time.perf_counter() - start) * 1000)
    return statistics.median(timings)
