"""Tests for the API-free DSFGDL backend foundation."""

import json
import unittest
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from backend.server import DSFGDLHandler


class BackendHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), DSFGDLHandler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_health(self):
        with urlopen(self.base + "/health") as response:
            data = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(data["ok"])
            self.assertFalse(data["ai_ready"])

    def test_capabilities_are_honest_about_ai_status(self):
        with urlopen(self.base + "/v1/capabilities") as response:
            data = json.loads(response.read())
            self.assertEqual(data["provider"], "unconfigured")
            self.assertIn("designer_generation", data["planned"])

    def test_ask_reports_missing_provider(self):
        request = Request(
            self.base + "/v1/ask",
            data=json.dumps({"message": "Decorate this section"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 501)
        data = json.loads(caught.exception.read())
        self.assertEqual(data["error"], "provider_not_configured")

    def test_unknown_route(self):
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + "/not-a-route")
        self.assertEqual(caught.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
