"""Time five queries before and after adding indexes, and read the planner's explanation."""
import sqlite3

from indexlab import build_table, explain, time_query

CITIES = ["cairo", "alexandria", "giza", "luxor", "aswan"]
rows = [(CITIES[i % 5], "view" if i % 7 else "click", 1_700_000_000 + i, (i % 100) / 10)
        for i in range(200_000)]

db = sqlite3.connect(":memory:")
print(f"loaded {build_table(db, rows)} rows into an in-memory SQLite table")

queries = {
    "equality on city (20% of rows)": ("SELECT count(*) FROM events WHERE city = ?", ("cairo",)),
    "narrow range on ts": ("SELECT count(*) FROM events WHERE ts BETWEEN ? AND ?", (1_700_050_000, 1_700_050_100)),
    "newest 10 in one city": ("SELECT id, ts FROM events WHERE city = ? ORDER BY ts DESC LIMIT 10", ("giza",)),
    "prefix LIKE": ("SELECT count(*) FROM events WHERE city LIKE ?", ("cai%",)),
    "infix LIKE": ("SELECT count(*) FROM events WHERE city LIKE ?", ("%iro%",)),
}

before = {}
for label, (sql, params) in queries.items():
    before[label] = (time_query(db, sql, params), explain(db, sql, params))

db.execute("CREATE INDEX idx_city ON events(city)")
db.execute("CREATE INDEX idx_ts ON events(ts)")
db.execute("CREATE INDEX idx_city_ts ON events(city, ts)")
db.execute("ANALYZE")

print()
print(f"{'query':34} {'before ms':>10} {'after ms':>9} {'speedup':>8}")
for label, (sql, params) in queries.items():
    after = time_query(db, sql, params)
    print(f"{label:34} {before[label][0]:10.2f} {after:9.2f} {before[label][0] / after:8.1f}x")

print()
for label in ("equality on city (20% of rows)", "narrow range on ts", "infix LIKE"):
    print(f"{label}")
    print(f"  before: {before[label][1]}")
    print(f"  after : {explain(db, *queries[label])}")
