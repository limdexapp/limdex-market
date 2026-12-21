# Limdex Market

Schedule trade ads, get alerts for matching ads and track marketplace prices on Windows.

[Download Market](https://limdex.app/downloads#market) · [Guide](https://limdex.app/docs-rolimons) · [Discord support](https://discord.gg/fBh9XFJJyP)

![Ad Poster with a draft and a stopped loop](docs/screenshots/ad-poster.png)

[More offline examples](docs/screenshots.md) · [Architecture](docs/architecture.md) · [Limdex projects](https://github.com/limdexapp/limdex)

Limdex is for ages 13+. If you’re 13–17, a parent or legal guardian must review and accept the [Terms of Use](https://limdex.app/docs-terms.html) with you before you use Limdex. They must also accept Roblox’s terms on your behalf for Roblox use. The [service terms](https://github.com/limdexapp/limdex/blob/main/site/guides.json) are separate from the MIT license for the source code. **Adurite requires 18+**, including Deals, its alert links and the optional Adurite Helper. Follow each provider’s rules and use automation only with permission.

## Verify the source and ZIP

These instructions build a Windows ZIP from source. Limdex does not distribute Windows binaries on GitHub. Check the owner and project against `limdexapp/limdex-market`. Start in an empty folder and save the commit ID.

```powershell
git clone https://github.com/limdexapp/limdex-market.git "Rolimons Ecosystem"
Set-Location -LiteralPath "Rolimons Ecosystem"
git rev-parse HEAD
```

Follow the instructions below to [build the Windows package](#build-and-test-from-source). In PowerShell, set `$arch` to the architecture you built and run these commands from that checkout.

```powershell
$arch = 'x64'  # or 'x86' for the 32-bit build
$zip = ".\build\release\rolimons-app-windows-$arch.zip"
(Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash
Get-Content -LiteralPath "$zip.sha256"
```

Compare all 64 hexadecimal characters before extracting. Check that `commit` and `platform` in the extracted `BUILD.json` match the revision and architecture you built. Stop if either check fails. A matching hash alone cannot identify the publisher.

<a id="start-on-windows-x64"></a>

## Start on Windows

Check **Settings → System → About → System type**. Choose **x64** on 64-bit Intel or AMD Windows. Choose **x86** for the 32-bit app.

The ZIP includes Python. Install [WebView2 Evergreen](https://developer.microsoft.com/en-us/microsoft-edge/webview2/) and the Microsoft Visual C++ v14 runtime that matches the **app**, [x64](https://aka.ms/vc14/vc_redist.x64.exe) or [x86](https://aka.ms/vc14/vc_redist.x86.exe).

Use a fresh installation folder away from the source checkout and older settings. Extract the entire ZIP into `Rolimons Ecosystem\dist`. Keep `RolimonsApp.exe` beside `_internal`. Read `README.txt` and agree to the Windows component conditions in `THIRD_PARTY_NOTICES.txt` before use. Distributors must obtain the required agreement for each build before delivery. Back up the old installation with the app closed before updating. Startup can contact providers. Leave account fields empty on first inspection.

Open **Ad Poster** to inspect a draft. Check **Trade Alerts** or **Adurite Deals** before starting a service. If asked to resume, choose **Keep stopped** while reviewing.

**Adurite Deals** checks the total for each selected payment method, up to $10 per 1,000 value. **Public UAID only** skips copies without a public history link. **Item history** opens the seller’s shared copy on Rolimon’s using Adurite’s collectible instance ID (CIIID). No extension is required.

If Adurite denies access, Deals stops. The first nonempty scan after starting Deals writes a single `UAID fields` line to `app.log` beside the executable. It records field names, types and counts. For troubleshooting, share just that line and keep the rest of the log private.

[Troubleshoot startup, remove local data or reinstall](docs/setup.md#recovery-and-removal)

## Windows updates

When a newer release with signed update metadata is available, select the download arrow to see [what changed](CHANGELOG.md). If prompted for a signed package, follow the [Windows update instructions](docs/setup.md#windows-updates). For a local build, choose **Build update**, then **Restart and update** when your work is saved and tasks are stopped. **Settings → Check for updates** checks manually.

The app builds locally with Git and Python 3.12 on Windows x64. [Update requirements and recovery](docs/setup.md#windows-updates)

## Optional Chrome extensions

Select the puzzle piece beside Settings or open **Settings → Extensions**. Each extension works independently. Keep Chrome open and allow about a minute for a connection. **Connected** confirms a recent local signal only. Check staging or sync setup separately.

- [Limdex Catalog for Chrome](https://chromewebstore.google.com/detail/limdex-catalog/bhdhbhoeibkjhcajcpanjknkigcnkhmd) 1.4 or later can send matched IDs and filters to Market 0.2.4 or later on Windows. Firefox users need Catalog 1.4 and Market 0.2.5 or later. Choose the corresponding browser in setup or in Market settings. Disable any old unpacked Catalog copy first. Enable the optional connector during setup or in **Settings → Extensions → Catalog → Set up**. In Catalog settings, choose **Connect to Market**. Return to the preview and choose **Send to Market**. Review the selection under **Adurite Deals → Catalog** and choose **Load staged items** to apply it. Disconnect in the browser and choose **Remove connector** in Market to turn off the integration. Browser-only use requires neither step.
- [Adurite Helper](adurite-extension/README.md) highlights the item and price from a new alert. Without it, alerts open the usual homepage. Clear **Use Adurite Helper when connected** and save to always use plain links.
- [Credential Sync](https://github.com/limdexapp/limdex-trades/tree/main/extension) is the optional cookie importer for Trades and Market. Windows protects saved session values for the current user. Update both apps and the helper together.

## Build and test from source

In a fresh Windows checkout named `Rolimons Ecosystem`, use 64-bit Python 3.12 and a separate environment. See [setup](docs/setup.md) for runtime files and optional sibling paths.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip check
python -m playwright install chromium
python tools/run_checks.py
```

To build a ZIP on Windows x64, open PowerShell in a fresh checkout for each architecture, separate from your test environment. Set `$arch` to `x64` or `x86`. The setup script verifies Astral’s Python 3.12.16 archive with OpenSSL 3.5.10 before creating `build/release-python` and `.venv`. Use `--archive PATH` for a cached copy. The x86 build compiles a [pinned curl binding](docs/third-party/CURL-X86.md) because the Python package has no matching Windows wheel.

```powershell
$arch = 'x64'  # or 'x86'
python -I tools/release_env.py --arch $arch
.\.venv\Scripts\Activate.ps1
if ($arch -eq 'x86') { python -I tools/build_curl_x86.py }
python -m pip install -r requirements.lock.txt
python -m pip check
.\build.bat
python tools/prepare_release.py --exe RolimonsApp.exe --arch $arch
```

Use only the ZIP in `build/release` for distribution. The local `dist` folder can contain extra Microsoft runtime files or user data. Keep the notices and separate library sources together. Read the [redistribution terms](docs/attribution.md) before sharing a build.

[History](https://github.com/limdexapp/limdex-market/commits/main/) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE) · [Third-party terms](docs/attribution.md)
