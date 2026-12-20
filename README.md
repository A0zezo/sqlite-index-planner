# sqlite-index-planner

What an index actually does to a query in SQLite: five queries timed before and after adding indexes, next to the planner's own explanation of what it chose. Some get thousands of times faster and some get nothing, which is the point.

## Layout

```
indexlab/lab.py       build_table, explain, time_query
tests/test_lab.py     6 tests
demo.py               the run below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
loaded 200000 rows into an in-memory SQLite table

query                               before ms  after ms  speedup
equality on city (20% of rows)           5.35      0.76      7.0x
narrow range on ts                       4.74      0.00   1473.4x
newest 10 in one city                    9.96      0.00   2480.9x
prefix LIKE                              7.28      6.39      1.1x
infix LIKE                               8.22      7.72      1.1x

equality on city (20% of rows)
  before: SCAN events
  after : SEARCH events USING COVERING INDEX idx_city_ts (city=?)
narrow range on ts
  before: SCAN events
  after : SEARCH events USING COVERING INDEX idx_ts (ts>? AND ts<?)
infix LIKE
  before: SCAN events
  after : SCAN events USING COVERING INDEX idx_city_ts
```

`python -m pytest -q`:

```
......                                                                   [100%]
6 passed in 0.01s
```

## What the numbers say

- Narrow range on the timestamp column: 4.74 ms to under the timer's resolution, a 1473x median speedup, and the plan changes from `SCAN events` to `SEARCH events USING COVERING INDEX idx_ts`.
- Newest ten rows in one city: 9.96 ms to under resolution, because the composite index `(city, ts)` answers both the filter and the ordering.
- Equality on a column with five distinct values: 5.35 ms to 0.76 ms, 7x. An index helps, but it still reads a fifth of the table.
- `LIKE 'cai%'` and `LIKE '%iro%'` both stay around 6 to 8 ms, a 1.1x change. Neither uses the index for the match; the infix pattern cannot, and the prefix pattern did not here.
- The after times print as 0.00 ms because they fall below the clock resolution, so treat the large speedup factors as "faster than this timer can see" rather than exact.

## Limits

- Everything runs in an in-memory database, so there is no disk I/O. On a real file the absolute times and the planner's choices can differ.
- One SQLite version, one machine, medians of seven runs. A single run of these queries is not a benchmark.
- `ANALYZE` runs once after the indexes are built; a table whose data changes a lot needs it again.
- The tests check that results are identical with and without an index and that the plan text mentions the index. They do not assert timings, because timing assertions are flaky.
- Indexes cost write time and disk space, which nothing here measures.
