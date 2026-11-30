import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from lumen import server
from lumen.db import connect


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Fake built UI, so tests do not need npm.
        cls.tmp = Path(tempfile.mkdtemp())
        web = cls.tmp / "dist"
        (web / "assets").mkdir(parents=True)
        (web / "index.html").write_text("<!doctype html>")
        (web / "assets" / "app.css").write_text("a{}")
        (web / "assets" / "app.js").write_text("1")
        (cls.tmp / "secret.txt").write_text("secret")
        web_patch = mock.patch.object(server, "WEB_DIR", web)
        web_patch.start()
        cls.addClassCleanup(web_patch.stop)
        with mock.patch.object(server, "connect", lambda: connect(":memory:")), \
                mock.patch.object(server, "load_scorer", lambda: None):
            cls.httpd = server.make_server(port=0)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def get(self, path):
        with urllib.request.urlopen(self.base + path) as r:
            return r.status, r.headers["Content-Type"], r.read()

    def test_serves_page_css_and_js_with_right_types(self):
        self.assertIn("text/html", self.get("/")[1])
        self.assertIn("text/css", self.get("/assets/app.css")[1])
        self.assertIn("text/javascript", self.get("/assets/app.js")[1])

    def test_caller_setting_is_returned_in_config(self):
        req = urllib.request.Request(self.base + "/api/settings/caller", method="POST",
                                     data=json.dumps({"name": "Test Caller", "revision": 1}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as response:
            self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(self.get("/api/config")[2])["caller_name"], "Test Caller")

    def test_static_route_blocks_path_traversal(self):
        for path in ("/../secret.txt", "/..%2Fsecret.txt", "/assets/../../secret.txt"):
            with self.subTest(path=path), self.assertRaises(urllib.error.HTTPError) as ctx:
                self.get(path)
            self.assertEqual(ctx.exception.code, 404)

    def test_missing_build_says_how_to_build(self):
        with mock.patch.object(server, "WEB_DIR", self.tmp / "nope"), self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/")
        self.assertEqual(ctx.exception.code, 503)
        self.assertIn("npm run build", json.loads(ctx.exception.read())["error"])

    def test_config_and_create_lead(self):
        cfg = json.loads(self.get("/api/config")[2])
        self.assertIn("Haneco", cfg["brands"])
        req = urllib.request.Request(self.base + "/api/leads", method="POST",
                                     data=json.dumps({"name": "Test Co", "brand": "Haneco"}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            self.assertEqual(r.status, 201)
        names = [row["name"] for row in json.loads(self.get("/api/leads")[2])]
        self.assertEqual(names, ["Test Co"])

    def post(self, path, body):
        req = urllib.request.Request(self.base + path, method="POST", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())

    def test_trait_and_callback_routes(self):
        lead = self.post("/api/leads", {"name": "Test Route Co", "brand": "JWL"})["id"]
        tid = self.post("/api/traits", {"lead_id": lead, "name": "Ships overseas", "save": True})["id"]
        self.assertIn("Ships overseas", json.loads(self.get("/api/traits")[2])["company"])
        self.post(f"/api/traits/{tid}", {"note": "Mostly Europe"})
        self.assertEqual(json.loads(self.get(f"/api/leads/{lead}")[2])["traits"][0]["note"], "Mostly Europe")
        self.post(f"/api/traits/{tid}/delete", {})
        self.assertNotIn("Ships overseas", json.loads(self.get("/api/traits")[2])["company"])
        self.post("/api/activities", {"lead_id": lead, "outcome": "CALLBACK", "callback_date": "2026-11-24",
                                      "expecting_call": True})
        self.assertEqual([r["section"] for r in json.loads(self.get("/api/callbacks")[2])], ["expecting"])


if __name__ == "__main__":
    unittest.main()

    def test_script_routes(self):
        lead = self.post("/api/leads", {"name": "Test Script Co", "brand": "JWL"})["id"]
        scripts = json.loads(self.get("/api/scripts")[2])
        pitch = next(s for s in scripts if s["name"] == "Pitch")
        text = json.loads(self.get(f"/api/leads/{lead}/script?script_id={pitch['id']}")[2])["text"]
        self.assertIn("Test Script Co", text)
        self.assertNotIn("Save on Energy", text)
        new = self.post("/api/scripts", {"name": "Test voicemail", "body": "Hi from {company}"})["id"]
        self.post("/api/scripts", {"id": new, "name": "Test voicemail", "body": "Bye from {company}"})
        self.assertEqual(json.loads(self.get(f"/api/leads/{lead}/script?script_id={new}")[2])["text"], "Bye from Test Script Co")
        self.post(f"/api/scripts/{new}/delete", {})
        self.assertNotIn(new, [s["id"] for s in json.loads(self.get("/api/scripts")[2])])
        with mock.patch.object(server, "ai_available", lambda: False), self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post(f"/api/leads/{lead}/personalize", {"text": "Hi"})
        self.assertEqual(ctx.exception.code, 400)
