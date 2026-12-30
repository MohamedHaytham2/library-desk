"""Measure the two lookup strategies on the same catalogue and the same queries.

Writes results.json. Run it yourself: python3 bench.py
"""
from __future__ import annotations

import json
import random
import statistics
import time

import data
from store import Catalog


def timed(fn, queries):
    samples = []
    for query in queries:
        start = time.perf_counter_ns()
        fn(query)
        samples.append((time.perf_counter_ns() - start) / 1000.0)
    return samples


def main():
    books = data.build()
    start = time.perf_counter()
    catalog = Catalog(books)
    build_ms = (time.perf_counter() - start) * 1000

    rng = random.Random(11)
    hits = [rng.choice(books)["title"][:4] for _ in range(600)]
    misses = [f"غير موجود {i}" for i in range(200)]
    bisect_hits = timed(catalog.prefix, hits)
    linear_hits = timed(catalog.linear, hits)
    bisect_misses = timed(catalog.prefix, misses)
    linear_misses = timed(catalog.linear, misses)
    exact_samples = timed(catalog.exact, [rng.choice(books)["title"] for _ in range(400)])

    bisect_median = statistics.median(bisect_hits)
    linear_median = statistics.median(linear_hits)
    bisect_miss = statistics.median(bisect_misses)
    linear_miss = statistics.median(linear_misses)
    exact_median = statistics.median(exact_samples)

    result = {
        "books": len(books),
        "distinct_titles": len(catalog.keys),
        "build_ms": round(build_ms, 1),
        "hit_queries": len(hits),
        "miss_queries": len(misses),
        "prefix_hit_median_us": round(bisect_median, 1),
        "prefix_hit_p95_us": round(statistics.quantiles(bisect_hits, n=20)[18], 1),
        "linear_hit_median_us": round(linear_median, 1),
        "hit_speedup": round(linear_median / bisect_median, 1),
        "prefix_miss_median_us": round(bisect_miss, 1),
        "linear_miss_median_us": round(linear_miss, 1),
        "miss_speedup": round(linear_miss / bisect_miss, 1),
        "linear_worst_us": round(max(linear_misses + linear_hits), 1),
        "exact_median_us": round(exact_median, 1),
    }
    with open("results.json", "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
