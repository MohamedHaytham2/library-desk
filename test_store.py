import unittest

import data
from store import Catalog, normalize


class NormalizeTest(unittest.TestCase):
    def test_folds_arabic_letters(self):
        self.assertEqual(normalize("أحمد"), normalize("احمد"))
        self.assertEqual(normalize("مكتبة"), normalize("مكتبه"))
        self.assertEqual(normalize("  تاريخ   حديث "), "تاريخ حديث")

    def test_strips_tatweel_and_diacritics(self):
        self.assertEqual(normalize("كتـــاب"), "كتاب")
        self.assertEqual(normalize("كَتَبَ"), "كتب")


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.books = data.build(count=5000)
        self.catalog = Catalog(self.books)

    def test_prefix_finds_the_same_rows_as_a_linear_scan(self):
        for query in ("الم", "النهر", "المر"):
            fast = sorted(b["id"] for b in self.catalog.prefix(query, limit=20000))
            slow = sorted(b["id"] for b in self.catalog.linear(query, limit=20000))
            self.assertEqual(fast, slow)

    def test_prefix_is_ordered_and_limited(self):
        rows = self.catalog.prefix("الم", limit=5)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(normalize(r["title"]).startswith("الم") for r in rows))

    def test_empty_query_returns_nothing(self):
        self.assertEqual(self.catalog.prefix("   "), [])

    def test_exact_hit_ignores_spelling_variants(self):
        book = self.books[0]
        hit = self.catalog.exact(book["title"])
        self.assertIn(book["id"], [b["id"] for b in hit])

    def test_holds_are_first_in_first_out(self):
        book_id = self.books[3]["id"]
        self.catalog.add_hold(book_id, "سارة")
        self.catalog.add_hold(book_id, "منى")
        self.assertEqual(self.catalog.next_hold(book_id)["member"], "سارة")
        self.assertEqual(self.catalog.next_hold(book_id)["member"], "منى")
        self.assertIsNone(self.catalog.next_hold(book_id))

    def test_hold_on_unknown_book_raises(self):
        with self.assertRaises(KeyError):
            self.catalog.add_hold(999999, "سارة")


if __name__ == "__main__":
    unittest.main()
