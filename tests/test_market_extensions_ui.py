"""Offline extension discovery and Catalog visibility in Market."""
import unittest

from playwright.sync_api import expect

from tests import test_thumbnail_stability as fixtures


class ExtensionSettingsTests(unittest.TestCase):
    setUpClass = classmethod(fixtures.ThumbnailStabilityTests.setUpClass.__func__)
    tearDownClass = classmethod(fixtures.ThumbnailStabilityTests.tearDownClass.__func__)
    tearDown = fixtures.ThumbnailStabilityTests.tearDown

    def setUp(self):
        fixtures.ThumbnailStabilityTests.setUp(self)
        self.status = dict(catalog=False, adurite=False, credentials=False, staged=False)
        self.page.route("**/api/extensions", lambda route: route.fulfill(json=self.status))
        self.page.wait_for_function("!checkingExtensions")
        self.catalog = self.page.locator('[data-subtab="extension"]')
        self.selector = self.page.locator('[data-subtab="selector"]')
        self.settings = self.page.locator("#extensionsBtn")
        self.page.locator('[data-tab="deals"]').click()

    def refresh(self, **status):
        self.status.update(status)
        self.page.wait_for_function("!checkingExtensions")
        self.page.evaluate("pollExtensions()")

    def settings_group(self):
        expect(self.page.locator("#extensionsTitle")).to_be_focused()
        expect(self.page.locator("#settingsOverlay")).to_be_hidden()
        expect(self.page.locator("#extensionsDialog")).to_be_visible()

    def test_discovery_preserves_unsaved_settings(self):
        self.settings.click()
        self.settings_group()
        statuses = self.page.locator(".extension-status")
        expect(statuses).to_have_text(["Waiting for Chrome"] * 3)
        self.refresh(credentials=True)
        expect(statuses).to_have_text(["Waiting for Chrome", "Waiting for Chrome", "Detected"])
        expect(self.page.locator("#saveHelper")).to_be_disabled()
        self.page.locator("#marketExtension-adurite button").first.click()
        setting = self.page.get_by_label("Use Adurite Helper when connected")
        setting.uncheck()
        self.refresh(adurite=True)
        self.page.evaluate("openExtensions('catalog')")
        expect(statuses).to_have_text(["Waiting for Chrome", "Detected", "Detected"])
        expect(setting).not_to_be_checked()
        expect(self.page.locator("#saveHelper")).to_be_enabled()
        self.page.keyboard.press("Escape")
        expect(self.settings).to_be_focused()
        expect(self.catalog).to_be_visible()

    def test_catalog_setup_stays_available_without_detection(self):
        expect(self.catalog).to_be_visible()
        self.selector.press("ArrowRight")
        action = self.page.locator("#marketCatalogAction")
        expect(self.catalog).to_be_focused()
        expect(action).to_have_text("Set up Catalog")
        self.page.get_by_role("button", name="Dismiss Catalog tip").click()
        expect(self.page.get_by_role("button", name="Dismiss Catalog tip")).to_be_hidden()
        action.click()
        expect(self.page.locator("#catalogSetup")).to_be_visible()
        expect(self.page.locator("#marketExtension-catalog")).to_have_class("extension-row is-highlighted")
        self.page.keyboard.press("Escape")
        expect(action).to_be_focused()
        self.refresh(catalog=True, catalogConnection=True)
        expect(action).to_have_text("Import from Catalog")
        self.refresh(catalog=False, catalogConnection=False)
        expect(action).to_have_text("Set up Catalog")

    def test_credential_guide_placement_and_verified_status_preserve_settings(self):
        self.page.evaluate("openSettings()")
        group = self.page.locator("#roliCreds")
        group.locator(":scope > summary").click()
        action = self.page.locator("#marketCredentialsAction")
        session = self.page.locator("#s_routility_manual_session")
        session.fill("fictional=draft")
        guide = group.get_by_role("link", name="Watch guide")
        url = "https://limdex.app/docs-credential-sync#credential-sync-guide"
        expect(guide).to_have_attribute("href", url)
        expect(guide).to_have_attribute("target", "_blank")
        self.page.context.route("https://limdex.app/**", lambda route: route.fulfill(body="Offline guide fixture"))
        action.focus()
        self.page.keyboard.press("Tab")
        expect(guide).to_be_focused()
        with self.page.expect_popup() as popup:
            guide.press("Enter")
        popup.value.wait_for_load_state()
        self.assertEqual(popup.value.url, url)
        popup.value.close()
        expect(session).to_have_value("fictional=draft")

        action.click()
        card = self.page.locator("#marketExtension-credentials")
        state = card.locator(".extension-status")
        expect(card.get_by_role("button", name="Credential Sync setup and status")).to_be_focused()
        expect(card.get_by_role("link", name="Watch guide")).to_have_attribute("href", url)
        expect(card.get_by_role("link", name="Repair installation")).to_have_attribute(
            "href", "https://limdex.app/docs-credential-sync#credential-sync-repair")
        expect(state).to_have_text("Waiting for Chrome")
        expect(card.locator("#credentialsLastSync")).to_be_hidden()
        self.refresh(credentials=True)
        expect(state).to_have_text("Detected")
        expect(action).to_have_text("Set up Credential Sync")
        expect(card.locator("#credentialsLastSync")).to_be_hidden()
        self.refresh(credentialsConnection=True)
        expect(state).to_have_text("Ready")
        expect(action).to_have_text("Manage sync")
        expect(card.locator("#credentialsLastSync")).to_be_hidden()
        self.refresh(credentialLastSync={"rolimons": 1797971340})
        expect(card.locator("#credentialsLastSync")).to_contain_text("Last sync")
        self.refresh(credentials=False, credentialsConnection=False)
        expect(state).to_have_text("Waiting for Chrome")
        expect(card.locator("#credentialsLastSync")).to_contain_text("(Rolimons)")
        expect(session).to_have_value("fictional=draft")

    def test_preview_is_frozen_and_failure_preserves_last_success(self):
        self.refresh(staged=True, revision="first", preview={"ids": [101], "saved_at": 1797900000})
        self.catalog.click()
        self.refresh(staged=True, revision="second", preview={"ids": [202], "saved_at": 1797900120},
                     exportError="SAVE_FAILED")
        expect(self.page.locator("#catalogExportStatus")).to_contain_text("A newer export is available.")
        expect(self.page.locator("#catalogExportStatus")).to_contain_text("The latest export failed.")
        self.assertEqual(self.page.evaluate("stagedInfo.ids"), [101])
        self.assertEqual(self.page.evaluate("[...snipeSel]"), [])
        self.page.locator("#btn-load-app-export").click()
        self.page.wait_for_function("snipeSel.has('101')")
        self.page.locator("#marketCatalogAction").click()
        self.page.wait_for_function("stagedInfo.ids[0] === 202")
        self.assertEqual(self.page.evaluate("stagedInfo.ids"), [202])
        self.assertEqual(self.page.evaluate("[...snipeSel]"), ["101"])
        expect(self.page.locator("#appExportInfo")).to_contain_text("1 item staged")
        self.page.locator("#btn-load-app-export").click()
        self.page.wait_for_function("snipeSel.has('202')")
        self.refresh(catalog=False, catalogConnection=False)
        self.assertEqual(self.page.evaluate("[...snipeSel]"), ["202"])
        expect(self.catalog).to_be_visible()

    def test_diagnostics_match_clipboard_without_leaking_settings(self):
        self.refresh(adurite=True, staged=True, exportError="SAVE_FAILED", injected="PRIVATE_ACCOUNT")
        self.settings.click()
        self.page.locator("#marketDiagnostics > summary").click()
        self.page.evaluate("""() => {
          $('s_discord_token').value = 'PRIVATE_SYNTHETIC_SECRET';
          $('s_player_id').value = '123456789';
          Object.defineProperty(navigator, 'clipboard', {configurable: true,
            value: {writeText(text){window.fixtureClipboard = text; return Promise.resolve();}}});
        }""")
        preview = self.page.locator("#marketDiagnosticsPreview").text_content()
        self.assertIn("Adurite Helper: Detected", preview)
        self.assertIn("SAVE_FAILED", preview)
        for omitted in ("PRIVATE_ACCOUNT", "PRIVATE_SYNTHETIC_SECRET", "123456789", "http://"):
            self.assertNotIn(omitted, preview)
        self.page.locator("#marketCopyDiagnostics").click()
        expect(self.page.locator("#marketDiagnosticsStatus")).to_have_text("Diagnostics copied.")
        self.assertEqual(self.page.evaluate("window.fixtureClipboard"), preview)
        self.page.evaluate("() => { navigator.clipboard.writeText = () => Promise.reject(new Error('PRIVATE_ERROR')); }")
        self.page.locator("#marketCopyDiagnostics").click()
        expect(self.page.locator("#marketDiagnosticsStatus")).to_contain_text("Could not copy.")
        expect(self.page.locator("#marketDiagnosticsPreview")).to_be_focused()

    def test_release_notes_dismiss_and_reopen_without_blocking_deals(self):
        self.page.evaluate("cfg.app.dismissed_release_notes = []; initializeMarketNotes()")
        notes = self.page.locator("#marketWhatsNew")
        expect(notes).to_be_visible()
        self.assertEqual(notes.evaluate("el => getComputedStyle(el).position"), "fixed")
        self.assertLessEqual(notes.bounding_box()["width"], 385)
        expect(self.page.locator("#marketAlerts")).to_be_visible()
        self.page.locator("#dismissMarketWhatsNew").click()
        self.page.evaluate("initializeMarketNotes()")
        expect(self.page.locator("#marketWhatsNew")).to_be_hidden()
        self.page.locator("#settingsBtn").click()
        self.page.locator("#settingsOverlay .modal-top button").first.click()
        expect(self.page.locator("#marketWhatsNew")).to_be_visible()
        expect(self.page.locator("#marketWhatsNewTitle")).to_be_focused()
        expect(self.page.locator("#settingsOverlay")).to_be_visible()
        notes.get_by_text("Check extension connections").click()
        expect(self.page.locator("#extensionsDialog")).to_be_visible()
        self.page.keyboard.press("Escape")
        expect(self.page.locator("#settingsOverlay")).to_be_visible()
        expect(self.page.locator("[data-open-release]")).to_be_focused()

    def test_update_links_are_distinct_and_sample_opens_the_guide(self):
        self.settings.click()
        for name in ("catalog", "adurite", "credentials"):
            card = self.page.locator("#marketExtension-" + name)
            card.locator("button[aria-controls]").click()
            targets = card.locator("a").evaluate_all("links => links.map(link => link.href)")
            self.assertEqual(len(set(targets)), len(targets))
        sample = self.page.get_by_role("link", name="Watch sample alert")
        expect(sample).to_have_attribute("href", "https://limdex.app/docs-adurite#adurite-helper-guide")

    def test_settings_cards_fit_both_themes(self):
        for theme in ("dark", "light"):
            self.page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
            for width, height in ((1250, 900), (480, 540), (320, 500)):
                self.page.set_viewport_size({"width": width, "height": height})
                self.settings.click()
                self.settings_group()
                for name in ("catalog", "adurite", "credentials"):
                    card = self.page.locator("#marketExtension-" + name)
                    button = card.locator("button[aria-controls]")
                    button.click()
                    panel = self.page.locator("#" + button.get_attribute("aria-controls"))
                    expect(panel).to_be_visible()
                    self.assertTrue(panel.locator("a").evaluate_all(
                        "links=>links.every(link=>link.rel==='noopener noreferrer')"))
                    self.assertTrue(self.page.locator("#extensionsDialog").evaluate(
                        "el=>el.scrollWidth<=el.clientWidth+1"))
                    button.click()
                    expect(panel).to_be_hidden()
                self.page.keyboard.press("Escape")
                expect(self.settings).to_be_focused()
