# Setup

For a packaged Windows installation, follow the [Windows instructions](../README.md#install).
Install missing Microsoft runtimes before opening the executable. Extract the entire ZIP into one folder.

Limdex is for ages 13+. If you’re 13–17, a parent or legal guardian must review and accept the [Terms of Use](https://limdex.app/docs-terms) with you before you use Limdex. They must also accept Roblox’s terms on your behalf for Roblox use. The [service terms](https://limdex.app/docs-terms) are separate from the MIT license for the source code. **Adurite requires 18+**, including Deals, its alert links and the optional Adurite Helper.

## Windows updates

The packaged app checks its public GitHub release at launch and every 12 hours. It sends no settings or account information. The arrow appears only for a newer stable release with a valid signature. A missing release or failed check leaves the app running. Development runs skip automatic checks.

If the app requests a signed package, keep your current installation until one is available. Back up your data, verify the new ZIP and extract it to a separate folder. In the EXE’s Properties, check **Digital Signatures** for a valid signature from the expected publisher before opening it. A locally compiled update would lose that signature.

For unsigned builds with **Build update** available:

1. Back up your data. On Windows x64, put Git and Python 3.12 on PATH. Use a writable local folder and the [build prerequisites](../README.md#build-from-source).
2. Select the arrow and read the release notes. **Build update** checks the signed commit against its Git tag and builds the same architecture in a separate folder. This downloads source, Python and dependencies from GitHub and PyPI. Keep the app open until the build finishes.
3. Save your work and stop active tasks. **Restart and update** verifies the files again, replaces the app and keeps the prior program files in a neighboring `Limdex-recovery-…` folder. Keep your separate data backup until you have confirmed your settings.

If replacement fails, check the recovery folder before reopening. To roll back, quit the app and use the old program files together with their matching data backup. A fresh manual build also works if automatic checks are unavailable.

The updater builds from signed source metadata. It never downloads a prebuilt Windows ZIP. Review the Windows conditions in `THIRD_PARTY_NOTICES.txt` before using the build. If you distribute a ZIP, obtain each recipient’s agreement for that exact build first.

## Recovery and removal

- **Cannot start**. Check that the app folder is writable and contains both the executable and `_internal`. Install the [Microsoft runtimes](https://limdex.app/docs-install). If port 5100 is busy, close any other instance you control and retry. Keep `app.log` private.
- **Unreadable settings**. Close the app and preserve the whole folder. Restore `data/config.json` from a known good backup of this installation. If none exists, extract a clean copy under an empty parent folder and reconfigure it. Check your settings before starting any task.
- **Remove access**. Stop tasks. Disable Credential Sync before clearing credentials. Remove the optional extensions you installed and use their matching host uninstallers. Disconnect unwanted Discord destinations only if both apps should stop using them. Revoke webhooks in Discord and sessions at each provider when retiring access.
- **Remove local data**. Quit the app from the notification area if hidden. The ZIP is portable. Remove its extracted folder after backing up anything you need. Review source `data`, `dist/data`, logs, recovery folders, backups and the Recycle Bin for remaining private copies. Keep shared Discord data in `%LOCALAPPDATA%\Limdex\Discord` if either app still needs it. Remove that folder only when retiring both apps’ connections.
- **Reinstall**. Extract the whole verified ZIP into an empty folder. Open it with no old profile nearby to start fresh, or restore your matching `data` backup before launch. Check your account and destinations before resuming.
- **Adurite access errors**. If Adurite denies access, Deals stops. The first nonempty scan after starting Deals writes a single `UAID fields` line to `app.log` beside the executable recording field names, types, and counts. Share only that line when troubleshooting and keep the rest of the log private.

## Run from source

These development steps use Windows x64 and 64-bit Python 3.12. Use a virtual
environment. Native desktop behavior has not been validated on macOS/Linux.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.lock.txt
python main.py
```

The application starts a loopback-only Flask UI inside pywebview. Enter your
own configuration in Settings. A clean clone contains no credentials or
historical account data. First launch can automatically import settings from legacy scripts nearby
and copy the parent’s `data` folder into `dist` if `dist/data` does not exist.
An existing `dist/data` is left in place. Use an empty parent folder for a clean first launch. An ordinary startup may contact providers.

```powershell
.\build.bat
```

Keep the executable with its companion `_internal` folder. Runtime `data/`
belongs to the installation that created it; back it up before moving or
replacing an installation. Do not upload that folder.

Use these sibling directory names for source tests. The Chrome Web Store version of Catalog needs no sibling folder.

```powershell
git clone https://github.com/limdexapp/limdex-market.git "Rolimons Ecosystem"
git clone https://github.com/limdexapp/limdex-trades.git "Trade Bot Ecosystem"
git clone https://github.com/limdexapp/limdex-catalog.git "Rolimons Extension"
```

## Extension connections

Catalog, Credential Sync and Adurite Helper work independently. Enable or remove only the extension or connector you need.

- For **Export to Limdex**, install the optional [Catalog Setup connector](https://limdex.app/docs-catalog). Export from Catalog, then open **Adurite Deals > Catalog > Import from Catalog**. Review the count and saved time. **Load staged items** applies that review to Deals. **Load filters** recalculates the supported criteria and may produce different results. If an installed edition still shows **Send to Market**, use **Settings > Extensions > Catalog > Older Market-only connector** and follow that edition's connection settings. Browser copy and file downloads do not require either connector.
- For Adurite Helper, keep its Chrome profile open and allow about a minute for detection. Open a new alert in that same profile. Clear **Use Adurite Helper when connected** in Settings and save to use plain links. [Adurite Helper setup](../adurite-extension/README.md)
- **Waiting for Chrome** means Market has no recent signal. **Detected** confirms only the signal. **Ready** confirms a successful recent check from Catalog Setup. A browser signal can last briefly after the browser closes. Your latest successful export remains available.
- Open **Extension troubleshooting** in Settings to preview and copy connection checks for support.

## Discord notifications on Windows

In **Settings**, open Discord and select **Connect Discord**. Pick a channel where you can manage webhooks and authorize the connection. Choose a private channel if alerts include trade or account details. Select **Send test alert** to post a single message.

One channel can receive Ad Poster, Trade Alerts, Adurite Deals and Trades updates. Both apps use the same connection under your Windows account. For a separate destination, choose **Add channel**, approve it in Discord and change **Channel assignments**. Use **Manage** to give the channel a local name. Assignments take effect immediately. The scheduled Sender is separate.

The first connection takes over from the advanced bot settings. **Disconnect** forgets that channel on this PC in both apps. Its assigned alerts stop until reassigned. Disconnecting does not reactivate the old bot. To revoke a webhook, remove it in the Discord server’s integration settings. Discord issues a new webhook on every authorization, even if you choose the same channel again.

### For maintainers

Register one Discord application for both apps. Add `http://127.0.0.1:51743/discord/callback` to its OAuth2 redirects. Set `LIMDEX_DISCORD_CLIENT_ID` to the public Application ID for local runs. For a distributed build, set `APPLICATION_ID` in `core/discord_oauth.py` in both projects before packaging. The connection button is unavailable without a valid ID. Keep secrets out of builds.

The desktop app uses [Discord’s webhook flow](https://docs.discord.com/developers/topics/oauth2#webhooks) with S256 PKCE. It opens a temporary loopback listener for a single request and waits up to five minutes. Only one desktop app can start authorization at a time.

## Tests

```powershell
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python tools/run_checks.py
```

This runner tests a disposable source copy. It blocks provider DNS and
socket calls and native curl HTTP, and restricts Chromium networking. The
loopback UI and mocked browser routes remain available.

With all three source folders named as above, run
`python tools/run_checks.py --siblings` to include the trade card renderer,
packaged icon and Catalog filter checks.

## Check a package

Follow the [release build steps](../README.md#build-from-source) in
a fresh checkout for each target. Select x64 or x86 before creating the
environment and use the same target when packaging.
For x86, build the curl binding before installing the locked dependencies.
The ZIP and its checksum and build record appear under `build/release`.
Check the source commit in `BUILD.json` and each entry in `SHA256SUMS.txt`.
These records do not authenticate the publisher.

For a local launch check, extract to a disposable folder without previous
settings. Run `.\RolimonsApp.exe --offline-check`. This skips provider warmup and
restricts the app's network calls to loopback. Use only blank settings.
This diagnostic still writes local files and does not replace OS isolation.
