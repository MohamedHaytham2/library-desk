"""In-memory catalogue for the library desk.

Three structures do the work:
  * a hash index (dict) from a normalised title to book ids, for an exact hit;
  * a sorted list of those keys searched with bisect, for a prefix hit;
  * one FIFO queue (deque) per book, for holds.

The linear scan lives here too, so the benchmark compares like with like:
same normalised keys, same query list, only the lookup strategy differs.
"""
from __future__ import annotations

import unicodedata
from bisect import bisect_left
from collections import defaultdict, deque


def normalize(text: str) -> str:
    """Fold a title to a search key: no diacritics, no tatweel, unified letters."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("\u0640", "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")):
        text = text.replace(a, b)
    return " ".join(text.split()).casefold()


class Catalog:
    def __init__(self, books):
        self.books = list(books)
        self.by_id = {b["id"]: b for b in self.books}
        self.norm_titles = [normalize(b["title"]) for b in self.books]

        self.by_title = defaultdict(list)
        for book, key in zip(self.books, self.norm_titles):
            self.by_title[key].append(book["id"])
        self.keys = sorted(self.by_title)

        self.holds = defaultdict(deque)
        self.hold_seq = 0

    # --- lookups -----------------------------------------------------------
    def exact(self, query):
        return [self.by_id[i] for i in self.by_title.get(normalize(query), [])]

    def prefix(self, query, limit=12):
        key = normalize(query)
        if not key:
            return []
        out = []
        i = bisect_left(self.keys, key)
        while i < len(self.keys) and self.keys[i].startswith(key):
            for book_id in self.by_title[self.keys[i]]:
                out.append(self.by_id[book_id])
                if len(out) >= limit:
                    return out
            i += 1
        return out

    def linear(self, query, limit=12):
        """The same prefix search done the plain way: walk the shelf, one title at a time."""
        key = normalize(query)
        out = []
        if not key:
            return out
        for book, norm in zip(self.books, self.norm_titles):
            if norm.startswith(key):
                out.append(book)
                if len(out) >= limit:
                    break
        return out

    def get(self, book_id):
        return self.by_id.get(book_id)

    # --- holds -------------------------------------------------------------
    def add_hold(self, book_id, member):
        book = self.by_id.get(book_id)
        if book is None:
            raise KeyError(book_id)
        self.hold_seq += 1
        self.holds[book_id].append({"member": member.strip() or "زائر", "seq": self.hold_seq})
        return len(self.holds[book_id])

    def next_hold(self, book_id):
        queue = self.holds.get(book_id)
        if not queue:
            return None
        return queue.popleft()

    def hold_list(self):
        rows = []
        for book_id, queue in self.holds.items():
            if not queue:
                continue
            book = self.by_id[book_id]
            rows.append({
                "id": book_id,
                "title": book["title"],
                "author": book["author"],
                "queue": list(queue),
            })
        rows.sort(key=lambda r: r["queue"][0]["seq"])
        return rows
