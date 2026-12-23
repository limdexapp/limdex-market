"""Keep export controls compact without losing access to filters."""
from playwright.sync_api import expect
from tests import test_market_extensions_ui as ui
import unittest


class StagedControls(unittest.TestCase):
    setUpClass = classmethod(ui.ExtensionSettingsTests.setUpClass.__func__)
    tearDownClass = classmethod(ui.ExtensionSettingsTests.tearDownClass.__func__)
    setUp = ui.ExtensionSettingsTests.setUp
    tearDown = ui.ExtensionSettingsTests.tearDown
    refresh = ui.ExtensionSettingsTests.refresh

    def test_filters_and_import_fit_on_one_line(self):
        p=self.page
        p.set_viewport_size({"width":390,"height":680})
        self.refresh(staged=True,revision="sample",preview={"ids":[101,202],"filters":{"rcf_premium_min":"5"}})
        self.catalog.click()
        expect(p.locator("#btn-run-export-filters")).to_be_enabled()
        expect(p.locator("#exportMetadata,#appExportInfo,#stagedDetails,#stagedTime")).to_have_count(0)
        positions = p.locator(".staged-actions button:visible").evaluate_all(
            "els=>els.map(el=>el.getBoundingClientRect().y+el.offsetHeight/2)")
        self.assertEqual(len(positions),3)
        self.assertLess(max(positions)-min(positions),2)
