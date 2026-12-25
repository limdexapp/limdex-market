"""Exercise credential controls with synthetic drafts and intercepted requests."""
from copy import deepcopy
import unittest
from urllib.parse import urlsplit

from playwright.sync_api import expect

from tests import test_thumbnail_stability as fixtures
from webui.server import _masked_config


class CredentialSettingsTests(unittest.TestCase):
    setUpClass = classmethod(fixtures.ThumbnailStabilityTests.setUpClass.__func__)
    tearDownClass = classmethod(fixtures.ThumbnailStabilityTests.tearDownClass.__func__)
    setUp = fixtures.ThumbnailStabilityTests.setUp
    tearDown = fixtures.ThumbnailStabilityTests.tearDown

    def test_only_one_draft_shows_and_it_is_masked_on_timeout_or_close(self):
        page = self.page
        page.clock.install()
        page.evaluate("openSettings()")
        page.locator("#roliCreds > summary").click()
        session = page.locator("#s_routility_manual_session")
        session_eye = page.get_by_role("button", name="Show RoUtility session cookies")
        rolimons = page.locator("#s_roli_verification")
        rolimons_eye = page.get_by_role("button", name="Show Rolimons verification")
        session.fill("fixture=demo")
        rolimons.fill("fictional-verification")
        expect(session).to_have_attribute("type", "password")
        expect(rolimons).to_have_css("-webkit-text-security", "disc")
        self.assertFalse(rolimons.evaluate("el => el.dispatchEvent(new Event('copy', {cancelable: true}))"))

        session_eye.press("Space")
        expect(session_eye).to_have_attribute("aria-pressed", "true")
        expect(session).to_have_attribute("type", "text")
        expect(rolimons).to_have_css("-webkit-text-security", "disc")
        rolimons_eye.click()
        expect(session).to_have_attribute("type", "password")
        expect(rolimons).to_have_css("-webkit-text-security", "none")
        self.assertTrue(rolimons.evaluate("el => el.dispatchEvent(new Event('copy', {cancelable: true}))"))
        rolimons_eye.click()
        expect(rolimons).to_have_css("-webkit-text-security", "disc")
        rolimons_eye.click()
        page.clock.fast_forward(15_001)
        expect(rolimons).to_have_css("-webkit-text-security", "disc")
        expect(rolimons_eye).to_have_attribute("aria-pressed", "false")

        session_eye.click()
        page.keyboard.press("Escape")
        expect(page.locator("#settingsOverlay")).to_be_hidden()
        expect(session).to_have_attribute("type", "password")
        page.evaluate("openSettings()")
        page.locator("#roliCreds > summary").click()
        expect(session).to_have_value("fixture=demo")
        expect(rolimons).to_have_value("fictional-verification")
        expect(page.locator("#settingsSave")).to_be_enabled()

    def test_saved_values_are_field_scoped_and_kept_out_of_drafts_and_requests(self):
        page = self.page
        page.clock.install()
        fixture = deepcopy(fixtures._DEFAULTS)
        session_value = "fixture=market-saved-private"
        adurite_value = "market-other-saved-private"
        fixture["poster"]["routility_manual_session"] = session_value
        fixture["adurite"]["cookies"] = {"fixture": adurite_value}
        masked = _masked_config(fixture)
        page.evaluate("""values => {
          window.revealedFields = [];
          window.pywebview = {api: {reveal_saved_setting(field) {
            window.revealedFields.push(field);
            return Promise.resolve({value:values[field]});
          }}};
        }""", {"s_routility_manual_session": session_value, "s_cookies": adurite_value})
        page.route("**/api/config?full=1", lambda route: route.fulfill(json=masked))
        page.evaluate("loadCfg()")
        page.evaluate("openSettings()")
        requests = []
        page.on("request", lambda req: requests.append(req))
        page.locator("#roliCreds > summary").click()
        eye = page.get_by_role("button", name="Show RoUtility session cookies")
        field = page.locator("#s_routility_manual_session")
        revealed = page.locator("#s_routility_manual_session-saved")
        expect(field).to_have_value("•" * 8)
        self.assertEqual(page.evaluate("window.revealedFields"), [])
        eye.press("Space")
        expect(revealed).to_have_value(session_value)
        expect(revealed).to_have_attribute("readonly", "")
        expect(eye).to_be_focused()
        expect(field).to_have_value("•" * 8)
        expect(page.locator("#settingsSave")).to_be_disabled()
        self.assertNotIn(session_value, page.evaluate("saveFingerprint('settings')"))
        eye.press("Space")
        expect(revealed).to_have_count(0)
        expect(field).to_have_attribute("type", "password")

        eye.press("Space")
        page.locator("#tab-settings").get_by_text("Adurite", exact=True).click()
        adurite_eye = page.get_by_role("button", name="Show Adurite cookies")
        adurite_eye.click()
        expect(revealed).to_have_count(0)
        expect(page.locator("#s_cookies-saved")).to_have_value(adurite_value)
        page.clock.fast_forward(15_001)
        expect(page.locator("#s_cookies-saved")).to_have_count(0)
        expect(adurite_eye).to_have_attribute("aria-pressed", "false")
        expect(page.locator("#s_cookies")).to_have_value("•" * 8)
        eye.click()
        page.evaluate("window.dispatchEvent(new Event('blur'))")
        expect(revealed).to_have_count(0)
        eye.click()
        page.keyboard.press("Escape")
        expect(revealed).to_have_count(0)
        self.assertFalse(any(secret in (req.post_data or "")
                             for req in requests for secret in (session_value, adurite_value)))

    def test_a_pending_reveal_is_discarded_when_settings_close(self):
        page = self.page
        page.evaluate("""() => {
          window.pywebview = {api: {reveal_saved_setting() {
            return new Promise(resolve => { window.completeReveal = resolve; });
          }}};
          openSettings();
        }""")
        page.locator("#roliCreds > summary").click()
        page.evaluate("document.querySelector('#s_roli_verification').value = secretMask")
        eye = page.get_by_role("button", name="Show Rolimons verification")
        eye.click()
        expect(eye).to_have_attribute("aria-busy", "true")
        page.keyboard.press("Escape")
        page.evaluate("window.completeReveal({value:'late-fixture'})")
        expect(page.locator("#s_roli_verification-saved")).to_have_count(0)

    def test_window_blur_and_backdrop_remask_without_logging_draft(self):
        page = self.page
        page.evaluate("cfg.app.debug = true; openSettings()")
        requests = []
        page.on("request", lambda req: requests.append(req))
        page.locator("#roliCreds > summary").click()
        session = page.locator("#s_routility_manual_session")
        eye = page.get_by_role("button", name="Show RoUtility session cookies")
        draft = "fixture=market-unsaved-private"
        session.fill(draft)
        with page.expect_request(lambda req: req.url.endswith("/api/ui/event") and
                                 req.post_data_json.get("control") == "Show RoUtility session cookies"):
            eye.click()
        expect(session).to_have_attribute("type", "text")
        page.evaluate("window.dispatchEvent(new Event('blur'))")
        expect(session).to_have_attribute("type", "password")
        eye.click()
        page.locator("#settingsOverlay").dispatch_event("mousedown")
        expect(page.locator("#settingsOverlay")).to_be_hidden()
        expect(session).to_have_attribute("type", "password")
        expect(session).to_have_value(draft)
        self.assertNotIn("/api/config", [urlsplit(req.url).path for req in requests])
        self.assertFalse(any(draft in (req.post_data or "") for req in requests))

    def test_compact_panel_and_sync_status(self):
        page = self.page
        page.evaluate("openSettings()")
        group = page.locator("#roliCreds")
        group.locator("summary").click()
        expect(group.locator(".field")).to_have_count(3)
        expect(group.locator("details, [data-reveal-only], .hint")).to_have_count(0)
        expect(group).not_to_contain_text("optional")
        expect(group.locator("#credentialReady")).to_be_hidden()
        page.evaluate("drawMarketExtensionStatus({credentials:true,credentialsConnection:true})")
        expect(group.locator("#credentialReady")).to_have_text("Sync ready")
        expect(group.locator("#credentialReady")).to_be_visible()
        for width in (1280, 390):
            page.set_viewport_size({"width": width, "height": 800})
            fields = group.locator(".field :is(input,textarea)").all()
            boxes = [field.bounding_box() for field in fields]
            self.assertEqual({box["height"] for box in boxes}, {36})
            self.assertEqual(len({box["x"] for box in boxes}), 1)
            self.assertEqual(len({box["width"] for box in boxes}), 1)
            for button, box in zip(group.locator(".secret-eye").all(), boxes):
                bounds = button.bounding_box()
                self.assertEqual(bounds["y"], box["y"])
                self.assertLessEqual(bounds["x"] + bounds["width"], width)

    def test_deleting_mask_clears_only_that_field_and_preserves_newer_draft(self):
        page = self.page
        config = deepcopy(fixtures._DEFAULTS)
        config["poster"].update(roli_verification="fixture", roblox_cookie="fixture")
        config["discord_sender"]["token"] = "fixture"
        masked = _masked_config(config)
        page.route("**/api/config?full=1", lambda route: route.fulfill(json=masked))
        page.evaluate("loadCfg()")
        page.evaluate("openSettings()")
        page.locator("#roliCreds > summary").click()
        expect(page.locator("#savedSessionRemoval input")).to_have_count(1)
        field = page.locator("#s_roli_verification")
        field.fill("")
        requests = []

        def save(route):
            requests.append(route.request.post_data_json)
            masked["poster"]["roli_verification"] = ""
            field.fill("newer-draft")
            route.fulfill(json={"ok": True})

        page.route("**/api/config", save)
        page.evaluate("saveCfg('settings')")
        self.assertEqual(requests, [{"poster": {"roli_verification": ""},
                                     "clear_secrets": ["poster.roli_verification"]}])
        expect(field).to_have_value("newer-draft")
        expect(page.locator("#s_discord_token")).to_have_value("•" * 8)
        expect(page.locator("#settingsSave")).to_be_enabled()
