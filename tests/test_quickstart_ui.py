"""Quick Start fresh-install gating, API validation, and Playwright UI tests."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from core import config as core_config
from core import state
from webui import server as srv


class QuickStartConfigTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="limdex_qs_cfg_")
        patcher = mock.patch.object(state, "data_dir", lambda: self._tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self._tmp, ignore_errors=True)
        seed = mock.patch.object(core_config, "seed_from_originals", lambda: None)
        seed.start()
        self.addCleanup(seed.stop)

    def test_fresh_install_sets_quickstart_seen_false_and_preserves_it(self):
        cfg = core_config.ensure_ready()
        self.assertIs(cfg["app"]["quickstart_seen"], False)
        reloaded = core_config.ensure_ready()
        self.assertIs(reloaded["app"]["quickstart_seen"], False)

    def test_existing_config_without_key_defaults_true(self):
        path = Path(core_config.config_path())
        path.write_text(json.dumps({"app": {"seeded": True}}), encoding="utf-8")
        cfg = core_config.ensure_ready()
        self.assertIs(cfg["app"]["quickstart_seen"], True)

    def test_existing_config_with_invalid_key_defaults_true(self):
        path = Path(core_config.config_path())
        path.write_text(json.dumps({"app": {"quickstart_seen": "no"}}), encoding="utf-8")
        cfg = core_config.ensure_ready()
        self.assertIs(cfg["app"]["quickstart_seen"], True)

    def test_api_exposes_and_validates_quickstart_seen(self):
        client = srv.create_app().test_client()
        self.assertIs(client.get("/api/config").get_json()["app"]["quickstart_seen"], False)
        for bad in ("true", 1, 0, None, []):
            with self.subTest(bad=bad):
                resp = client.post("/api/config", json={"app": {"quickstart_seen": bad}})
                self.assertEqual(resp.status_code, 400)
        self.assertIs(core_config.ensure_ready()["app"]["quickstart_seen"], False)
        self.assertEqual(client.post("/api/config", json={"app": {"quickstart_seen": True}}).status_code, 200)
        self.assertIs(client.get("/api/config").get_json()["app"]["quickstart_seen"], True)


class QuickStartUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="limdex_qs_ui_")
        self._data_patch = mock.patch.object(state, "data_dir", lambda: self._tmp)
        self._data_patch.start()
        self._seed_patch = mock.patch.object(core_config, "seed_from_originals", lambda: None)
        self._seed_patch.start()
        self.addCleanup(self._seed_patch.stop)
        self.addCleanup(self._data_patch.stop)
        self.addCleanup(shutil.rmtree, self._tmp, ignore_errors=True)
        self.app = srv.create_app()
        self.client = self.app.test_client()
        self.page = self.browser.new_page(viewport={"width": 1250, "height": 850}, reduced_motion="reduce")
        self.page.set_default_timeout(5000)
        self.errors = []
        self.page.on("pageerror", lambda err: self.errors.append(str(err)))
        self.page.route("**/*", self._serve)

    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors, [])

    def _serve(self, route):
        req = route.request
        url = urlsplit(req.url)
        if url.hostname != "127.0.0.1" or url.port != 5100:
            self.errors.append(f"Blocked unexpected host: {req.url}")
            return route.abort()
        if url.path == "/api/extensions":
            return route.fulfill(json={"catalog": False, "adurite": False, "credentials": False, "staged": False})
        if url.path in ("/api/inventory", "/api/poster/inventory"):
            return route.fulfill(json={"cards": [], "revision": 1, "player_id": ""})
        if url.path == "/api/tags":
            return route.fulfill(json=[])
        if url.path == "/api/catalog/prices":
            return route.fulfill(json={"prices": {}})
        if url.path.startswith("/api/catalog/"):
            return route.fulfill(json={"rows": []})
        if url.path.startswith("/api/discord/"):
            return route.fulfill(json={"connected": False, "setups": [], "available": False, "destinations": []})
        if url.path.endswith("/status"):
            return route.fulfill(json={"running": False, "daily_posted": 0, "routility_daily_posted": 0, "daily_cap": 60})
        if url.path == "/api/loops":
            return route.fulfill(json={"loops": []})
        headers = {}
        for name in ("origin", "sec-fetch-site"):
            if name in req.headers:
                headers[name] = req.headers[name]
        resp = self.client.open(
            url.path + ("?" + url.query if url.query else ""),
            method=req.method,
            base_url="http://127.0.0.1:5100",
            data=req.post_data_buffer,
            content_type=req.headers.get("content-type"),
            headers=headers,
        )
        route.fulfill(status=resp.status_code, body=resp.data, content_type=resp.content_type)
        resp.close()

    def _goto(self):
        self.page.goto("http://127.0.0.1:5100/")
        self.page.wait_for_function("cfgLoaded === true")

    def test_fresh_install_auto_opens_non_blocking_and_completes_across_reload(self):
        self._goto()
        card = self.page.locator("#quickStartCard")
        expect(card).to_be_visible()
        expect(card).to_have_attribute("aria-modal", "false")
        expect(self.page.locator("#quickStartStep")).to_have_text("Step 1 of 3")
        expect(self.page.locator("#quickStartTitle")).to_have_text("Connect your account")
        expect(self.page.locator("#quickStartBack")).to_be_disabled()
        expect(self.page.locator("#quickStartNext")).to_have_text("Next")

        # Non-blocking: tabs behind the card remain interactive while open.
        self.page.locator('[data-tab="alerts"]').click()
        expect(self.page.locator("#tab-alerts")).to_be_visible()
        expect(card).to_be_visible()

        self.page.locator("#quickStartNext").click()
        expect(self.page.locator("#quickStartStep")).to_have_text("Step 2 of 3")
        expect(self.page.locator("#quickStartTitle")).to_have_text("Build trade ads")
        expect(self.page.locator("#quickStartBack")).to_be_enabled()

        self.page.locator("#quickStartBack").click()
        expect(self.page.locator("#quickStartStep")).to_have_text("Step 1 of 3")

        self.page.locator("#quickStartNext").click()
        self.page.locator("#quickStartNext").click()
        expect(self.page.locator("#quickStartStep")).to_have_text("Step 3 of 3")
        expect(self.page.locator("#quickStartTitle")).to_have_text("Get alerts")
        expect(self.page.locator("#quickStartNext")).to_have_text("Done")

        with self.page.expect_response(lambda r: r.url.endswith("/api/config") and r.request.method == "POST"):
            self.page.locator("#quickStartNext").click()
        expect(card).to_be_hidden()
        self.assertIs(core_config.ensure_ready()["app"]["quickstart_seen"], True)

        # Reload with empty localStorage verifies server-side persistence.
        self.page.evaluate("localStorage.clear()")
        self.page.reload()
        self.page.wait_for_function("cfgLoaded === true")
        expect(card).to_be_hidden()

    def test_skip_and_escape_persist_quickstart_seen(self):
        self._goto()
        card = self.page.locator("#quickStartCard")
        expect(card).to_be_visible()
        with self.page.expect_response(lambda r: r.url.endswith("/api/config") and r.request.method == "POST"):
            self.page.locator("#quickStartSkip").click()
        expect(card).to_be_hidden()
        self.assertIs(core_config.ensure_ready()["app"]["quickstart_seen"], True)

        # Reset and verify Escape closes and persists.
        with core_config.config_edit() as cfg:
            cfg["app"]["quickstart_seen"] = False
            core_config.save_config(cfg)
        self.page.evaluate("localStorage.clear()")
        self.page.reload()
        self.page.wait_for_function("cfgLoaded === true")
        expect(card).to_be_visible()
        with self.page.expect_response(lambda r: r.url.endswith("/api/config") and r.request.method == "POST"):
            self.page.keyboard.press("Escape")
        expect(card).to_be_hidden()
        self.assertIs(core_config.ensure_ready()["app"]["quickstart_seen"], True)

    def test_existing_config_without_key_or_true_does_not_auto_open_and_settings_replays(self):
        path = Path(core_config.config_path())
        path.write_text(json.dumps({"app": {"seeded": True}}), encoding="utf-8")
        self._goto()
        card = self.page.locator("#quickStartCard")
        expect(card).to_be_hidden()

        # Also stays hidden when explicitly True.
        with core_config.config_edit() as cfg:
            cfg["app"]["quickstart_seen"] = True
            core_config.save_config(cfg)
        self.page.reload()
        self.page.wait_for_function("cfgLoaded === true")
        expect(card).to_be_hidden()

        # Settings "Quick Start" button closes Settings and replays from Step 1.
        self.page.locator("#settingsBtn").click()
        expect(self.page.locator("#settingsOverlay")).to_be_visible()
        self.page.locator("#quickStartBtn").click()
        expect(self.page.locator("#settingsOverlay")).to_be_hidden()
        expect(card).to_be_visible()
        expect(self.page.locator("#quickStartStep")).to_have_text("Step 1 of 3")
        expect(self.page.locator("#quickStartTitle")).to_have_text("Connect your account")
        expect(self.page.locator("#quickStartTitle")).to_be_focused()

        # Close X button hides it cleanly.
        self.page.locator("#quickStartClose").click()
        expect(card).to_be_hidden()


if __name__ == "__main__":
    unittest.main()
