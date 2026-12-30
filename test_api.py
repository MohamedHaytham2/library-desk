"""The page talks to the server over these routes; these tests hit a live one."""
import json
import threading
import unittest
import urllib.request

import server


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from http.server import ThreadingHTTPServer
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Desk)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as response:
            return json.loads(response.read())

    def test_search_returns_rows_and_a_time(self):
        body = self.get("/api/search?q=%D8%A7%D9%84%D9%85")
        self.assertGreater(body["count"], 0)
        self.assertGreater(body["took_us"], 0)
        self.assertTrue(body["results"][0]["title"].startswith("ال"))

    def test_search_with_no_match_is_empty_not_an_error(self):
        body = self.get("/api/search?q=zzzz")
        self.assertEqual(body["count"], 0)
        self.assertIsNone(body["exact_hit"])

    def test_bench_route_serves_the_measured_numbers(self):
        body = self.get("/api/bench")
        self.assertEqual(body["books"], 100000)
        self.assertIn("prefix_hit_median_us", body)


if __name__ == "__main__":
    unittest.main()
