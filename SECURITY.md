# Report a security concern

Use the repository’s **Security** tab and **Report a vulnerability** if available. If unavailable, ask [support@limdex.app](mailto:support@limdex.app) for a private reporting channel. Send only the product and version in that request. Wait for a verified private channel before sharing details. Do not put sensitive details in issues, discussions or pull requests.

Include the affected version or commit, platform, observed impact and steps using synthetic data. Remove account names, file paths, tokens, private URLs and metadata from images. Never attach settings, session files, raw logs, real trades or recipient lists. If access may have leaked, stop affected services, revoke sessions and rotate the exposed secrets at their providers. Deleting a file leaves earlier copies intact.

## Local credentials

Use standalone [Credential Sync Setup](https://limdex.app/downloads#credential-sync) to review your app locations and local connection. Older helpers can save plaintext again or miss protected values. [Credential Sync setup and upgrade](https://limdex.app/docs-credential-sync#credential-sync-setup)

On first read the app protects saved cookies, account tokens, webhook URLs, API keys and two-factor secrets using Windows current-user DPAPI. It verifies the encrypted data before replacing the file. The local settings API returns masks. In the Windows app, select a field's eye to show one saved value for up to 15 seconds. Leaving the app window or closing Settings hides the value. Enter a replacement or explicitly clear a saved value in Settings and save. Disable sync for that service first if you want it to stay cleared.

Windows programs running as you can still access these values. Other settings, logs and saves remain ordinary files. Imported source files and earlier backups are left intact. Keep them private. Restore protected backups under the original Windows profile. If you change accounts, keep the old files separate and reconnect from fresh settings. An unreadable protected file is never silently reset.

## Shared Discord notifications

The [Discord connection](docs/setup.md#discord-notifications-on-windows) requests only `webhook.incoming`. The app discards the OAuth access and refresh tokens. Windows protects the shared webhook credentials with user-scoped DPAPI in `%LOCALAPPDATA%\Limdex\Discord\connections.dpapi`. Programs running as the same Windows user can use these credentials. Keep that folder private.

Disconnecting stops future use by these apps on this computer. If a credential may be exposed, revoke the webhook in Discord. Existing legacy bot settings in app configuration files remain separate.

## Limdex Market data boundaries

Startup may refresh pricing or inventory. Depending on enabled features the app contacts Roblox, Rolimon’s, RoUtility, Adurite and Discord. Ads and scheduled messages can leave the device once you start or resume the relevant service. Stop services and choose **Keep stopped** if prompted.

Keep `data/`, `dist/data/`, logs, attachments and backups private. Older settings and backups can contain unencrypted credentials. Close the app before moving them. Clear saved credentials and `routility-session.json` where present and invalidate the corresponding sessions before disposing of a copy.

Optional Catalog staging writes IDs and filter settings locally. The standalone [Credential Sync](https://limdex.app/downloads#credential-sync) extension can write browser sessions to both source and packaged configurations. Disable its selected services, save and remove it from Chrome before clearing saved sessions. Remove the matching host registration with that installer’s uninstaller.

## Optional extension detection

Chrome extensions use alarms to send a fixed message to Market on this PC at `127.0.0.1:5100` once a minute. A local process listening on that port could see the extension type and browser-supplied origin. Market keeps only a time per extension in memory for the current process. It does not scan profiles, store extension IDs or receive credentials from these signals.

A signal is a hint for the UI and for adding public item details to new alert links. An unpacked extension ID varies by installation path, so another extension or local application could imitate it. It never grants access to a service or the app’s configuration. Disable automatic helper links if you share alerts across profiles and want plain links.

[Remove local settings and revoke access](docs/setup.md#recovery-and-removal).

## Testing and releases

Use disposable copies with blank settings, mock responses and external traffic blocked from startup. Treat executable files from forks as independent builds. Check the owner and repository against the [source instructions](README.md#build-from-source). Compare the ZIP with its matching `.zip.sha256` file and the commit in `BUILD.json` with your checkout. A matching hash alone cannot identify a publisher.
