# Limdex Adurite Helper for Firefox

Use desktop Firefox 140 or later and Limdex Market 0.2.2 or later on Windows. Adurite is for adults 18 and older. This helper highlights a match from a new Market alert after you open the item. Review the item, seller, price and payment details before choosing a listing.

## Try the local review build

1. In a disposable Firefox profile, open `about:debugging#/runtime/this-firefox`.
2. Choose **Load Temporary Add-on** and select the reviewed Firefox ZIP. The temporary add-on is removed when Firefox restarts.
3. In Market, choose **Settings** → **Extensions**. A recent presence message makes the helper **Detected**.
4. Open a new helper-enabled Market alert in that Firefox profile. Select the highlighted item to check its listings. Use **Dismiss** to close the helper.

The helper matches only links marked by Market. It fills the empty item search once. When a price changes, a listing sells or several listings match, review the available listings manually. The helper leaves selection and purchase actions to you.

## Permissions and removal

Firefox gives the helper access to the Adurite homepage to read item listings and prices on an opened alert. The helper sends a fixed presence message only to `127.0.0.1:5100` at installation, startup and once a minute. It does not include item details, browser activity, credentials or account data. The helper uses no cookie, storage or native messaging permission.

The Market alert link carries its item and listing details after `#`. Anyone with the alert can read those details. Adurite receives the regular search when the helper fills it.

Remove the temporary add-on from **This Firefox**. Market stops treating it as detected 135 seconds after its last message. Clear **Use Adurite Helper when connected** in Market Settings to use plain links immediately.

Build locally with Python 3.12 and Git from a clean Market checkout using `python tools/package_adurite_helper.py --browser firefox`. The ZIP is written to `build/adurite-helper-firefox-1.1.2.zip`.
