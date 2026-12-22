"""Test the loopback signal without starting a server or reading real settings."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from core import extensions
from webui.server import create_app


HOST = "http://127.0.0.1:5100"
ORIGIN = "chrome-extension://" + "a" * 32
PATH = "/api/extensions/presence/"
MARKER = b"limdex-presence-v1"
HEADERS = {"Origin": ORIGIN, "Sec-Fetch-Mode": "cors", "Sec-Fetch-Site": "cross-site"}


class ExtensionPresenceTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(extensions._seen, clear=True))
        self.enterContext(patch("core.debug.event"))
        self.enterContext(patch("core.debug.dlog"))
        self.clock = self.enterContext(patch("core.extensions.monotonic", return_value=10))
        self.staged = {}
        self.enterContext(patch("core.config.ensure_ready", return_value={
            "adurite": {"pending_app_export": self.staged}}))
        self.config = Path(self.enterContext(TemporaryDirectory())) / "config.json"
        self.sidecar = self.config.with_name(self.config.name + extensions.CREDENTIAL_STATUS_SUFFIX)
        self.enterContext(patch("core.config.config_path", return_value=str(self.config)))
        self.client = create_app().test_client(use_cookies=False)

    def signal(self, name="catalog", **overrides):
        args = dict(base_url=HOST, headers=HEADERS, data=MARKER, content_type="text/plain;charset=UTF-8")
        return self.client.post(PATH + name, **{**args, **overrides})

    def status(self):
        response = self.client.get("/api/extensions")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertNotIn("Access-Control-Allow-Origin", response.headers)
        return response.get_json()

    def test_independent_expiry_and_renewal_do_not_touch_staging(self):
        empty = dict(catalog=False, credentials=False, adurite=False, staged=False)
        self.assertEqual(self.status(), empty)
        for name in extensions.NAMES:
            response = self.signal(name)
            self.assertEqual((response.status_code, response.data), (204, b""))
            self.assertEqual(response.headers["Access-Control-Allow-Origin"], ORIGIN)
            self.assertNotIn("Access-Control-Allow-Credentials", response.headers)
        self.assertEqual(self.status(), dict(catalog=True, credentials=True, adurite=True, staged=False))
        self.clock.return_value += 60
        self.signal("adurite")
        self.clock.return_value += 75
        self.assertEqual(self.status(), dict(empty, adurite=True))
        self.clock.return_value += 60
        for field, value in (("ids", [101]), ("filters", {"min": 20})):
            self.staged.clear()
            self.staged[field] = value
            self.assertEqual(self.status(), dict(empty, staged=True))
        self.assertEqual(self.staged, {"filters": {"min": 20}})

    def test_write_only_signal_accepts_only_extension_origins(self):
        headers = {**HEADERS, "Sec-Fetch-Mode": "no-cors"}
        for origin in ("null", "", "https://example.test", HOST):
            self.assertEqual(self.signal(headers={**headers, "Origin": origin}).status_code, 403)
        self.assertFalse(self.status()["catalog"])
        for name in extensions.NAMES:
            result = self.signal(name, headers=headers)
            self.assertEqual((result.status_code, result.data), (204, b""))
            self.assertNotIn("Access-Control-Allow-Origin", result.headers)
            self.assertTrue(self.status()[name])
        self.assertEqual(self.client.post("/api/config", base_url=HOST, headers=headers, data=MARKER).status_code, 403)

    def test_preview_changes_without_disclosing_other_config_or_repeating_ids(self):
        self.staged.update(ids=[101], saved_at=42, unrelated="private")
        def read(revision):
            return self.client.get("/api/extensions", headers={"X-Catalog-Preview": revision}).get_json()
        initial = read("initial")
        self.assertEqual(initial["preview"], {"ids": [101], "saved_at": 42})
        self.assertNotIn("preview", read(initial["revision"]))
        self.staged["ids"] = [202]
        changed = read(initial["revision"])
        self.assertNotEqual(initial["revision"], changed["revision"])
        self.assertEqual(changed["preview"]["ids"], [202])

    def test_rejects_other_origins_hosts_and_payloads(self):
        for origin in ("https://example.test", "null", "", HOST, ORIGIN + ".test",
                       "chrome-extension://" + "x" * 32, ORIGIN + "/"):
            self.assertEqual(self.signal(headers={**HEADERS, "Origin": origin}).status_code, 403)
        for args in ({"base_url": "http://localhost:5100"}, {"base_url": "http://example.test"},
                     {"environ_base": {"REMOTE_ADDR": "192.0.2.1"}},
                     {"content_type": "application/json"}, {"data": b"x" * len(MARKER)},
                     {"data": MARKER + b"!"}, {"headers": {**HEADERS, "Cookie": "a=b"}},
                     {"headers": {**HEADERS, "Sec-Fetch-Mode": "navigate"}}):
            self.assertEqual(self.signal(**args).status_code, 403)
        for name in ("unknown", "catalog?x=1"):
            self.assertEqual(self.signal(name).status_code, 403)
        self.assertFalse(any(self.status().values()))

    def test_extensions_cannot_read_status_or_modify_settings(self):
        for method, path in (("GET", "/api/extensions"), ("POST", "/api/config"),
                             ("POST", "/api/ui/event")):
            response = self.client.open(path, method=method, headers=HEADERS, base_url=HOST)
            self.assertEqual(response.status_code, 403)
            self.assertNotIn("Access-Control-Allow-Origin", response.headers)

    def test_credential_sync_uses_recent_check_and_keeps_historical_success(self):
        clock = self.enterContext(patch("core.extensions.time", return_value=1797971400))
        recent = "2026-12-22T20:30:00Z"
        self.signal("credentials")
        self.assertTrue(self.status()["credentials"])
        self.assertNotIn("credentialsConnection", self.status())
        self.assertNotIn("credentialLastSync", self.status())
        record = {"version": 1, "browser_seen_at": recent, "connection_checked_at": recent,
                  "last_success": {"rolimons": "2026-12-22T20:29:00Z",
                                   "roblox": "2026-12-22T20:30:01Z", "unknown": recent},
                  "private": "FIXTURE-PRIVATE"}
        self.sidecar.write_text(json.dumps(record), encoding="utf-8")
        result = self.status()
        self.assertTrue(result["credentialsConnection"])
        self.assertEqual(result["credentialLastSync"], {"rolimons": 1797971340})
        self.assertNotIn("FIXTURE-PRIVATE", str(result))

        self.clock.return_value += 150
        clock.return_value += 150
        record["last_success"].pop("roblox")
        self.sidecar.write_text(json.dumps(record), encoding="utf-8")
        result = self.status()
        self.assertFalse(result["credentials"])
        self.assertNotIn("credentialsConnection", result)
        self.assertEqual(result["credentialLastSync"], {"rolimons": 1797971340})

    def test_invalid_status_and_browser_only_signals_cannot_claim_ready(self):
        clock = self.enterContext(patch("core.extensions.time", return_value=1797971400))
        browser = "2026-12-22T20:30:00Z"
        future = "2026-12-22T20:30:30Z"
        self.sidecar.write_text(json.dumps(dict(version=1, browser_seen_at=browser,
                                                connection_checked_at=future)), encoding="utf-8")
        self.assertTrue(self.status()["credentials"])
        self.assertNotIn("credentialsConnection", self.status())
        for record in (b'{"version":1', b" " * 1025, b'{"version":true}', b'["unexpected"]'):
            self.sidecar.write_bytes(record)
            self.assertFalse(self.status()["credentials"])
            self.assertNotIn("credentialsConnection", self.status())
        clock.return_value += 30
        self.sidecar.write_text(json.dumps(dict(version=1, connection_checked_at=browser)), encoding="utf-8")
        self.assertFalse(self.status()["credentials"])
        self.assertNotIn("credentialsConnection", self.status())
