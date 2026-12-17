"""Exercise the IDE launch path and the exact requests a cold board needs."""
import json
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

from check import server


class ReviewServerTests(unittest.TestCase):
    def test_local_origin_and_first_brief(self):
        with server(0) as httpd:
            worker = Thread(target=httpd.serve_forever, args=(0.02,), daemon=True)
            worker.start()
            self.addCleanup(worker.join, 2)
            url = f"http://127.0.0.1:{httpd.server_port}"
            client = build_opener(ProxyHandler({}))

            def get(path):
                with client.open(url + path, timeout=3) as response:
                    return response.read()

            try:
                self.assertIn(b"Tactical Evidence Engine", get("/"))
                for asset in ["app.js", "style.css", "mark.svg"]:
                    self.assertTrue(get("/" + asset))
                manifest = get("/data/manifest.json")
                doc = json.loads(manifest)
                first = doc["briefs"][0]
                bodies = [get(f"/data/shards/{team}-{first['map']}.json")
                          for team in (first["team"], doc["home"])]
                self.assertEqual(len(manifest) + sum(map(len, bodies)), 64699)
                with self.assertRaises(HTTPError) as error:
                    get("/check.py")
                self.assertEqual(error.exception.code, 404)
                error.exception.close()
            finally:
                httpd.shutdown()
