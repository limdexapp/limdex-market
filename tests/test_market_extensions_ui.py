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
        expect(self.page.locator("#saveHelper")).to_have_count(0)
        self.page.locator("#marketExtension-adurite button").first.click()
        setting = self.page.get_by_label("Highlight matching listings in deal alerts")
        setting.uncheck()
        self.refresh(adurite=True)
        self.page.evaluate("openExtensions('catalog')")
        expect(statuses).to_have_text(["Waiting for Chrome", "Detected", "Detected"])
        expect(setting).not_to_be_checked()
        expect(setting).to_be_enabled()
        self.page.keyboard.press("Escape")
        expect(self.settings).to_be_focused()
        expect(self.catalog).to_be_visible()

    def test_catalog_setup_stays_available_without_detection(self):
        expect(self.catalog).to_be_visible()
        self.selector.press("ArrowRight")
        action = self.page.locator("#catalogSetupAction")
        expect(self.catalog).to_be_focused()
        trigger = self.page.get_by_role("button", name="Catalog import")
        expect(trigger).to_be_hidden()
        expect(action).to_be_visible()
        action.click()
        expect(self.page.locator("#catalogSetup")).to_be_visible()
        self.page.keyboard.press("Escape")
        expect(action).to_be_focused()
        self.refresh(catalog=True, catalogConnection=True)
        expect(action).to_be_hidden()
        expect(trigger).to_be_visible()
        trigger.click()
        expect(trigger).to_have_attribute("aria-busy","true")
        expect(self.page.locator("#actionError")).to_contain_text("No items to import")
        self.page.locator("#actionError button").click()
        self.refresh(catalog=False, catalogConnection=False)
        expect(action).to_be_visible()
        expect(trigger).to_be_hidden()
        self.refresh(staged=True, revision="new", preview={"ids":[101]})
        expect(self.page.locator("#actionError")).to_be_hidden()
        self.assertEqual(self.page.evaluate("snipeSel.size"), 0)
        trigger.click()
        self.page.wait_for_function("snipeSel.has('101')")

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
        expect(card.get_by_role("link", name="Watch guide")).to_have_count(0)
        expect(card.get_by_role("link", name="Repair installation")).to_have_attribute(
            "href", "https://limdex.app/docs-credential-sync#credential-sync-repair")
        expect(state).to_have_text("Waiting for Chrome")
        self.refresh(credentials=True)
        expect(state).to_have_text("Detected")
        expect(action).to_have_text("Set up Credential Sync")
        self.refresh(credentialsConnection=True)
        expect(state).to_have_text("Ready")
        expect(action).to_have_text("Manage sync")
        self.refresh(credentialLastSync={"rolimons": 1797971340})
        self.refresh(credentials=False, credentialsConnection=False)
        expect(state).to_have_text("Waiting for Chrome")
        expect(session).to_have_value("fictional=draft")

    def test_failed_or_changed_export_never_applies_previous_items(self):
        p = self.page
        self.refresh(staged=True, revision="1", preview={"ids":[101]})
        self.catalog.click()
        self.status.update(revision="2",preview={"ids":[202]})
        p.locator("#btn-load-app-export").click()
        expect(p.locator("#actionError")).to_contain_text("Failed to import")
        self.assertEqual(p.evaluate("stagedInfo.ids"), [202])
        self.assertEqual(p.evaluate("[...snipeSel]"), [])
        p.locator("#actionError button").click()
        self.refresh(exportError="SAVE_FAILED")
        expect(p.locator("#stagedCell")).to_be_hidden()
        p.locator("#btn-load-app-export").click()
        expect(p.locator("#actionError")).to_contain_text("Failed to import")
        self.assertEqual(p.evaluate("[...snipeSel]"), [])
        p.locator("#actionError button").click()
        self.refresh(exportError=None,revision="3",preview={"ids":[303]})
        p.locator("#btn-load-app-export").dblclick()
        p.wait_for_function("snipeSel.has('303')")

    def test_failed_helper_save_rolls_back(self):
        p=self.page
        p.route("**/api/config",lambda r:r.fulfill(status=500,json={}))
        p.evaluate("openExtensions('adurite')")
        toggle=p.locator("#s_adurite_helper_auto")
        toggle.uncheck()
        expect(p.locator("#actionError")).to_contain_text("Failed to save preference")
        expect(toggle).to_be_checked()
        p.locator("#actionError button").click()
        expect(p.locator("#actionError")).to_be_hidden()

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

    def test_update_links_are_distinct_and_cards_have_no_guides(self):
        self.settings.click()
        for name in ("catalog", "adurite", "credentials"):
            card = self.page.locator("#marketExtension-" + name)
            card.locator("button[aria-controls]").click()
            targets = card.locator("a").evaluate_all("links => links.map(link => link.href)")
            self.assertEqual(len(set(targets)), len(targets))
        expect(self.page.locator("#extensionsDialog a[href*='guide']")).to_have_count(0)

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

    def test_prompts_dismiss_separately_and_return_as_actions(self):
        p = self.page
        self.refresh()
        p.locator("#helperPrompt [data-dismiss-setup]").click()
        self.catalog.click()
        p.evaluate("localStorage.setItem('limdex.setup.market-catalog','1')")
        expect(p.get_by_label("Dismiss Catalog setup")).to_have_count(0)
        self.refresh()
        expect(self.catalog).to_be_visible()
        expect(p.locator("#helperPrompt")).to_be_hidden()
        expect(p.locator("#catalogSetupAction")).to_be_visible()
        self.refresh(catalogConnection=True, adurite=True)
        expect(self.catalog).to_be_visible()
        expect(p.locator("#marketHelperAction")).to_have_text("Manage helper links")
        self.refresh(catalogConnection=False, adurite=False)
        expect(self.catalog).to_be_visible()
        expect(p.locator("#helperPrompt")).to_be_hidden()
        p.evaluate("openSettings()")
        p.locator("#roliCreds > summary").click()
        p.get_by_label("Dismiss Credential Sync setup").click()
        self.refresh()
        expect(p.locator("#marketCredentialsAction")).to_be_hidden()
        self.refresh(credentials=True, credentialsConnection=True)
        expect(p.locator("#marketCredentialsAction")).to_have_text("Manage sync")

    def test_clear_preview_leaves_manual_selection_and_shared_export_available(self):
        p = self.page
        self.refresh(staged=True, revision="a", preview={"ids":[101,202]})
        self.catalog.click()
        expect(p.locator("#btn-run-export-filters")).to_be_disabled()
        p.evaluate("snipeSel.add('303')")
        p.locator("#btn-clear-app-export").click()
        self.refresh()
        expect(p.locator("#stagedCell")).to_be_hidden()
        self.assertEqual(p.evaluate("[...snipeSel]"), ["303"])
        p.locator("#reviewCatalog").click()
        expect(p.locator("#stagedCell .invcard")).to_have_count(2)
        p.evaluate("snipeSel.clear()")
        p.locator("#btn-load-app-export").click()
        p.wait_for_function("extLoaded.size===2")
        p.locator("#btn-clear-app-export").click()
        p.wait_for_function("!snipeSel.size && !extLoaded.size")
        p.locator("#reviewCatalog").click()
        expect(p.locator("#stagedCell .invcard")).to_have_count(2)

    def test_full_catalog_can_be_paged_and_searched_without_changing_import(self):
        p = self.page
        self.refresh(staged=True, revision="bulk", preview={"ids":list(range(1000,1500))})
        self.catalog.click()
        self.catalog.click()
        expect(p.locator("#stagedCell .invcard")).to_have_count(21)
        for _ in range(23):
            p.locator("#stagedNext").click()
        expect(p.locator("#stagedCell .invcard")).to_have_count(17)
        p.locator("#stagedSearch").fill("1499")
        expect(p.locator("#stagedCell .invcard")).to_have_count(1)
        expect(p.locator("#stagedPager")).to_be_hidden()
        p.locator("#btn-load-app-export").click()
        p.wait_for_function("snipeSel.size===500")
