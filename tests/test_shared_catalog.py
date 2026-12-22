"""Shared Catalog records never mutate the last successful selection."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from core import catalog_host
from webui import server


class SharedCatalogTests(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": root}))
        self.folder = Path(root) / "Limdex" / "Catalog"
        self.folder.mkdir(parents=True)
        self.legacy = {"adurite": {"pending_app_export": {"ids": [7], "saved_at": 1700000000}}}
        self.latest = {"ids": [11, 13], "saved_at": 1797900000, "filters": {}, "revision": "a" * 32}

    def write(self, name, payload):
        (self.folder / name).write_text(json.dumps(payload), encoding="utf-8")

    def test_legacy_fallback_and_bounded_shared_snapshot(self):
        self.assertEqual(catalog_host.latest_export(self.legacy)["ids"], [7])
        self.write("export.json", self.latest)
        self.assertEqual(catalog_host.latest_export(self.legacy), self.latest)
        for bad in (dict(self.latest, ids=[1, 1]), dict(self.latest, ids=[True]),
                    dict(self.latest, IDs=[1]), dict(self.latest, filters={"unsafe": "value"}),
                    dict(self.latest, revision="malformed")):
            self.write("export.json", bad)
            self.assertEqual(catalog_host.latest_export(self.legacy)["ids"], [7])
        (self.folder / "export.json").write_bytes(b"x" * (catalog_host.LIMIT + 1))
        self.assertIsNone(catalog_host.shared_export())

    def test_status_payload_separates_latest_success_failure_and_connection(self):
        self.write("export.json", self.latest)
        self.write("attempt.json", {"revision": self.latest["revision"], "code": "SAVE_FAILED"})
        self.write("connection.json", {"checked_at": int(time.time()), "protocol": 1})
        with patch.object(server.core_config, "ensure_ready", return_value=self.legacy):
            app = server.create_app().test_client()
            response = app.get("/api/extensions", headers={"X-Catalog-Preview": "initial"})
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            status = response.get_json()
            self.assertEqual(status["preview"]["ids"], [11, 13])
            self.assertEqual(status["lastExportAt"], self.latest["saved_at"])
            self.assertEqual(status["exportError"], "SAVE_FAILED")
            self.assertIs(status["catalogConnection"], True)
            response = app.get("/api/extensions", headers={"X-Catalog-Preview": status["revision"]})
            self.assertNotIn("preview", response.get_json())
            self.write("export.json", dict(self.latest, revision="b" * 32))
            self.write("connection.json", {"checked_at": int(time.time()) - 136, "protocol": 1})
            status = app.get("/api/extensions").get_json()
            self.assertNotIn("exportError", status)
            self.assertNotIn("catalogConnection", status)
            self.assertTrue(status["staged"])

    def test_settings_response_omits_legacy_credential_sections(self):
        settings = {"credentials": {"legacy_secret": "PRIVATE_SYNTHETIC_1"},
                    "rolimons": {"legacy_secret": "PRIVATE_SYNTHETIC_2"},
                    "poster": {"roblox_cookie": "PRIVATE_SYNTHETIC_3"}}
        masked = server._masked_config(settings)
        self.assertNotIn("credentials", masked)
        self.assertNotIn("rolimons", masked)
        self.assertEqual(masked["poster"]["roblox_cookie"], server.MASK)
        self.assertNotIn("PRIVATE_SYNTHETIC_", json.dumps(masked))
