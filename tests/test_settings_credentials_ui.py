"""Exercise credential controls with synthetic drafts and intercepted requests."""
import unittest

from playwright.sync_api import expect

from tests import test_thumbnail_stability as fixtures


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

    def test_saved_placeholders_stay_masked_when_their_eyes_are_clicked(self):
        page = self.page
        page.evaluate("""() => {
          $('s_routility_manual_session').value = '•'.repeat(8);
          $('s_cookies').value = '•'.repeat(8);
          openSettings();
        }""")
        page.locator("#roliCreds > summary").click()
        page.get_by_role("button", name="Show RoUtility session cookies").click()
        expect(page.locator("#s_routility_manual_session")).to_have_attribute("type", "password")
        expect(page.locator("#settingsSecretStatus")).to_contain_text("Saved values stay masked.")
        page.locator("#tab-settings").get_by_text("Adurite", exact=True).click()
        eye = page.get_by_role("button", name="Show Adurite cookies")
        eye.click()
        expect(eye).to_have_attribute("aria-pressed", "false")
        expect(page.locator("#s_cookies")).to_have_css("-webkit-text-security", "disc")
