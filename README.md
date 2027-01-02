# Limdex Market

Auto-post trade ads, track real-time trade alerts, and monitor Adurite deals on Windows.

[Download](https://limdex.app/downloads#market) · [Watch Demo](https://youtu.be/UkDZ7a8mtNU) · [Guide](https://limdex.app/docs-rolimons) · [Discord](https://discord.gg/fBh9XFJJyP) · [Limdex Hub](https://github.com/limdexapp/limdex)

[![Release](https://img.shields.io/github/v/release/limdexapp/limdex-market?label=release)](https://github.com/limdexapp/limdex-market/releases/latest)
[![Checks](https://github.com/limdexapp/limdex-market/actions/workflows/checks.yml/badge.svg)](https://github.com/limdexapp/limdex-market/actions/workflows/checks.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/hero-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="docs/screenshots/hero-light.webp">
  <img src="docs/screenshots/hero-dark.webp" alt="Limdex Market Ad Poster running Rolimon’s and RoUtility loops">
</picture>

- **Ad Poster:** schedule and auto-post trade ads on Rolimon’s and RoUtility.
- **Trade Alerts:** watch live trade ads and send matching alerts straight to Discord.
- **Adurite Deals (18+):** track discounted listings and open seller history links.
- **Discord Sender:** schedule messages with shared Windows Discord connections.

## Install

Download the Windows x64 or x86 installer from [limdex.app/downloads#market](https://limdex.app/downloads#market), verify the SHA-256 hash on the agreement page, and run Setup. Manual ZIP extraction, runtime notes, and troubleshooting are in [docs/setup.md](docs/setup.md).

Limdex is for ages 13+ (13–17 require parent or guardian review of the [Terms of Use](https://limdex.app/docs-terms)). **Adurite Deals and Adurite Helper require 18+.**

### Optional extensions

- **Catalog:** [Chrome Web Store](https://chromewebstore.google.com/detail/limdex-catalog/bhdhbhoeibkjhcajcpanjknkigcnkhmd) · [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/limdex-catalog/) · [Guide](https://limdex.app/docs-catalog)
- **Adurite Helper (18+):** [Chrome Web Store](https://chromewebstore.google.com/detail/cekgmmnjfapmjopggmpbcemlembcljjm) · [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/limdex-adurite-helper/) · [Guide](https://limdex.app/docs-adurite)
- **Credential Sync:** [Download](https://limdex.app/downloads#credential-sync) · [Guide](https://limdex.app/docs-credential-sync)

## Build from source

With Windows x64 and Python 3.12 (clone into `Rolimons Ecosystem` when testing alongside sibling apps):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python tools/run_checks.py
```

For release ZIP packaging (`x64` or `x86`; `x86` also builds the [pinned curl binding](docs/third-party/CURL-X86.md)):

```powershell
$arch = 'x64'  # or 'x86'
python -I tools/release_env.py --arch $arch
.\.venv\Scripts\Activate.ps1
if ($arch -eq 'x86') { python -I tools/build_curl_x86.py }
python -m pip install -r requirements.lock.txt
.\build.bat
python tools/prepare_release.py --exe RolimonsApp.exe --arch $arch
```

[Setup](docs/setup.md) · [Architecture](docs/architecture.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT License](LICENSE)
