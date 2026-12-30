# رفّ (Raff) — a library desk that searches an index, not the shelf

A small library desk: 100,000 book records, a search box that answers as you type,
and a hold queue per book. English by default, with an العربية switch that mirrors the page to RTL. The point of the project is the data structures behind the box,
and the page shows the measured difference next to the search.

## What it does

* Prefix search over 100,000 titles through a sorted key list and `bisect`.
* Exact lookup through a hash index, so spelling variants (أ/ا, ة/ه, ى/ي, tatweel, diacritics) find the same book.
* A first-in-first-out hold queue per book, shown live in the side panel.
* A benchmark panel that runs the same queries through the index and through a plain scan of the shelf, and shows both times.

## How to run

```bash
python3 bench.py      # measures both strategies, writes results.json
python3 server.py     # the desk on http://127.0.0.1:8030
python3 -m unittest test_store test_api -q
```

No third-party packages: standard library only (see requirements.txt).

## Measured result

From `results.json`, on this machine, 100,000 books and 27,000 distinct titles:

| query | sorted index | plain shelf scan |
| --- | --- | --- |
| match found (median) | 5.7 µs | 29.1 µs |
| no match anywhere (median) | 2.5 µs | 5,580.8 µs |

A query that matches nothing is the expensive case for a scan: it walks every title, 5.6 ms,
while the index stops after a bisect. That is about 2,200 times faster, and the worst scan in
the run took 6.96 ms against a 15.8 µs 95th percentile for the index. Building the index takes
about 395 ms at startup.

The bars in the page use a log scale, because a linear one would hide the 5 µs rows completely
next to the 5.6 ms one.

## Limitations

* The catalogue is generated deterministically (`data.py`), not real bibliographic data. The
  timings are real; the books are synthetic.
* Everything is in memory. A restart rebuilds the index in about 0.4 s, and nothing persists.
* The scan is compared with the same normalisation and the same early exit at 12 rows, which is
  the fair comparison for this UI; a scan that had to count every match would be slower still.
* Single process, no concurrency control on the hold queues beyond the GIL.

## In plain language, for an interview

The box you type in has to answer while you type, so the work per keystroke has to stay tiny.
Two ways to find a title: look at every book until you find matches, or keep the titles sorted
once and jump straight to where your letters would be. The sorted list costs a one-time sort at
startup and then a binary search per keystroke, which is why the no-match case drops from
milliseconds to microseconds: a scan only gets cheap when it finds something early.

I measured both instead of asserting it, on the same 800 queries, and the page shows the numbers
it read from `results.json`, so the claim in the UI and the claim in the README are the same file.

