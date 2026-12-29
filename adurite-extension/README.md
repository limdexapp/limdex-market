# Limdex Adurite Helper

This optional browser extension (18+) finds the item and price from a new **Adurite Deals** alert in Limdex Market. Market works without it; new alerts use ordinary links when the helper is disconnected.

[Chrome Web Store](https://chromewebstore.google.com/detail/cekgmmnjfapmjopggmpbcemlembcljjm) · [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/limdex-adurite-helper/) · [Guide](https://limdex.app/docs-adurite)

## Install Adurite Helper

Install directly from the [Chrome Web Store](https://chromewebstore.google.com/detail/cekgmmnjfapmjopggmpbcemlembcljjm) or [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/limdex-adurite-helper/), then keep your browser open so Market detects it.

For a manual unpacked Chrome install:

1. Check the item and price before acting on any alert. Listings can change while the page loads.
2. Keep a verified Limdex Market checkout or extract the verified helper ZIP to a permanent folder. To build the ZIP from source, run `python tools/package_adurite_helper.py` in the checkout and look for `build/adurite-helper.zip`.
3. Open `chrome://extensions`, enable **Developer mode**, select **Load unpacked** and choose the folder containing this helper’s `manifest.json`.
4. Keep Chrome open. In Market, select the puzzle piece beside Settings. Allow about a minute for **Adurite Helper** to show **Detected**. **Use Adurite Helper when connected** starts on.
5. Open **View on Adurite** from a new alert in that browser profile. Older alerts keep their original links.

## Check a match

The helper fills an empty item search once. Open the highlighted item yourself. If a single listing matches the price and any supplied listing ID, the helper highlights it. Always check the item, seller, price and payment details on Adurite. You choose the listing, account and any purchase.

If the item sells, prices change, multiple listings match or the page hides an identifier, compare listings manually. **Dismiss** removes the highlight. While the Dismiss button has focus, you can also press Escape. The lookup stops after 30 seconds. A changed page layout can prevent matching.

## Access and removal

Chrome grants this extension access to the Adurite homepage. The helper reads item details and prices from the page. It needs no cookie, storage or native messaging permissions. Chrome’s alarms permission lets it send a fixed presence message to Market on this PC at `127.0.0.1:5100` at installation, browser startup and once a minute. The message excludes item details, account data and credentials. Adurite handles search as usual. Catalog and Credential Sync are separate.

When enabled, a link includes the item name, ID, type, price and any listing ID after `#`. These details are visible to anyone with the alert. The browser requests the usual homepage. Without the extension, the fragment remains in the address bar. The helper ignores ordinary visits.

For plain links immediately, clear **Use Adurite Helper when connected** in **Settings → Extensions** and save. Remove **Limdex Adurite Helper** at `chrome://extensions` to stop its signals. A connection expires 135 seconds after the last signal.
