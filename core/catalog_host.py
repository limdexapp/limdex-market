"""One browser native-messaging request per process. No WebView or local server."""
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import re
import struct
import sys
import tempfile
import time

NAME = "app.limdex.catalog"
ORIGIN = "chrome-extension://bhdhbhoeibkjhcajcpanjknkigcnkhmd/"
REGISTRY = r"Software\Google\Chrome\NativeMessagingHosts" + "\\" + NAME
FIREFOX_ID = "catalog@limdex.app"
FIREFOX_REGISTRY = r"Software\Mozilla\NativeMessagingHosts" + "\\" + NAME
FIREFOX_MANIFEST = NAME + ".firefox.json"
BROWSERS = {"chrome": (REGISTRY, NAME + ".json"), "firefox": (FIREFOX_REGISTRY, FIREFOX_MANIFEST)}
LIMIT = 1024 * 1024
FILTER = re.compile(r"rcf_(?:native_btn_filter-button-[\w-]{1,80}|native_txt_filter-[\w-]{1,64}|"
                    r"premium_(?:min|max)|custom_[a-z_-]{1,40}_(?:min|max)|deleted_items|drop_enabled|drop_cfg)", re.ASCII)


def registration(enabled, executable, registry, browser="chrome"):
    """Only manage this installation's per-user entry. Do not replace other hosts."""
    app = Path(executable).resolve(strict=True)
    if app.name.lower() != "rolimonsapp.exe":
        raise ValueError("Use the packaged Market app.")
    if browser not in BROWSERS:
        raise ValueError("Unknown Catalog browser.")
    key, filename = BROWSERS[browser]
    manifest = app.with_name(filename)
    if manifest.is_symlink() or manifest.is_junction():
        raise ValueError("Unexpected manifest link")
    user = registry.HKEY_CURRENT_USER
    try:
        current = registry.QueryValue(user, key)
    except FileNotFoundError:
        current = None
    if current is not None and Path(current) != manifest:
        raise ValueError("A different Market installation owns this connector.")
    if not enabled:
        if current is not None:
            registry.DeleteKey(user, key)
        manifest.unlink(missing_ok=True)
        return
    spec = {"name": NAME, "description": "Limdex Catalog for Market",
            "path": str(app), "type": "stdio"}
    if browser == "firefox":
        spec["allowed_extensions"] = [FIREFOX_ID]
    else:
        spec["allowed_origins"] = [ORIGIN]
    with tempfile.NamedTemporaryFile(mode="w", dir=app.parent, delete=False, encoding="utf8") as f:
        temp = Path(f.name)
        json.dump(spec, f)
    try:
        temp.replace(manifest)
        registry.SetValue(user, key, registry.REG_SZ, str(manifest))
    finally:
        temp.unlink(missing_ok=True)


def configure(enabled, browser="chrome"):
    if not getattr(sys, "frozen", False) or os.name != "nt":
        raise ValueError("Use the Windows build of Market.")
    import winreg
    registration(enabled, sys.executable, winreg, browser)


def registered(browser="chrome"):
    if os.name != "nt" or not getattr(sys, "frozen", False):
        return False
    import winreg
    key, filename = BROWSERS[browser]
    expected = Path(sys.executable).resolve().with_name(filename)
    try:
        return expected.is_file() and Path(winreg.QueryValue(winreg.HKEY_CURRENT_USER, key)) == expected
    except OSError:
        return False


def valid_id(value):
    return type(value) is int and 0 < value <= 9007199254740991


def validate(filters):
    if not isinstance(filters, dict) or len(filters) > 200:
        raise ValueError("Invalid filter count")
    for key, val in filters.items():
        if not FILTER.fullmatch(key) or not isinstance(val, str):
            raise ValueError("Invalid filter")
        if key == "rcf_deleted_items":
            deleted = json.loads(val)
            if not isinstance(deleted, list) or not all(re.fullmatch(r"[0-9]{1,16}", str(i)) for i in deleted):
                raise ValueError("Invalid exclusions")
        elif key == "rcf_drop_cfg":
            cfg = json.loads(val)
            if not isinstance(cfg, dict) or set(cfg) != {"max_value_threshold", "whitelist", "price_ranges"}:
                raise ValueError("Invalid drop rules")
            numbers = [cfg["max_value_threshold"]]
            bands = cfg["price_ranges"]
            if not isinstance(bands, list) or len(bands) > 3 or not isinstance(cfg["whitelist"], list):
                raise ValueError("Invalid ranges")
            for band in bands:
                if not isinstance(band, dict) or set(band) != {"low", "high", "tol"}:
                    raise ValueError("Invalid range")
                numbers.extend(band.values())
            if not all(type(n) in (int, float) and 0 <= n < 1e16 for n in numbers) or not all(map(valid_id, cfg["whitelist"])):
                raise ValueError("Invalid drop value")
        elif not re.fullmatch(r"true|false|[-+.\d,]{0,32}", val, re.ASCII):
            raise ValueError("Invalid setting")


def shared_record(name):
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        return None
    path = Path(local) / "Limdex" / "Catalog" / name
    try:
        with path.open("rb") as source:
            data = source.read(LIMIT + 1)
        return json.loads(data.decode("utf-8")) if len(data) <= LIMIT else None
    except (OSError, ValueError, RecursionError):
        return None


def shared_export():
    """Read the last successful Catalog Setup export without creating app data."""
    try:
        snapshot = shared_record("export.json")
        if not isinstance(snapshot, dict) or set(snapshot) != {"ids", "saved_at", "filters", "revision"}:
            return None
        ids = snapshot["ids"]
        saved = snapshot["saved_at"]
        revision = snapshot["revision"]
        if (not isinstance(ids, list) or not 1 <= len(ids) <= 50000 or not all(map(valid_id, ids))
                or len(set(ids)) != len(ids) or type(saved) is not int or not 0 < saved < 253402300800
                or not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{32}", revision)):
            return None
        validate(snapshot["filters"])
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return None
    return snapshot


def latest_export(settings):
    return shared_export() or settings.get("adurite", {}).get("pending_app_export")


def shared_connection():
    check = shared_record("connection.json")
    if not isinstance(check, dict):
        return False
    when = check.get("checked_at")
    return type(check.get("protocol")) is int and check["protocol"] == 1 and type(when) is int and 0 <= time.time() - when < 135


def latest_failure(revision):
    attempt = shared_record("attempt.json")
    if (isinstance(attempt, dict) and "revision" in attempt and attempt["revision"] == revision
            and attempt.get("code") in ("INVALID_EXPORT", "SAVE_FAILED")):
        return attempt["code"]
    return None


def stage(selection):
    from core import config
    with config.config_edit() as settings:
        settings["adurite"]["pending_app_export"] = selection
        config.save_config(settings)


def handle(message, save=stage):
    if message == {"action": "ping"}:
        return {"ok": True, "protocol": 1}
    if not isinstance(message, dict) or set(message) != {"action", "ids", "filters"} or message["action"] != "stage":
        raise ValueError("Unsupported operation")
    ids = message["ids"]
    if not isinstance(ids, list) or not 1 <= len(ids) <= 50000 or not all(map(valid_id, ids)):
        raise ValueError("Invalid item IDs")
    validate(message["filters"])
    save({"ids": ids, "saved_at": int(time.time()), "filters": message["filters"]})
    return {"ok": True, "count": len(ids)}


def serve(source, sink, save=stage):
    try:
        size, = struct.unpack("<I", source.read(4))
        if not 0 < size <= LIMIT:
            raise ValueError("Invalid length")
        data = source.read(size)
        if len(data) != size:
            raise ValueError("Short message")
        # Legacy first-run diagnostics must never enter the native message pipe.
        with redirect_stdout(None):
            reply = handle(json.loads(data.decode("utf8")), save)
    except (OSError, ValueError, TypeError, KeyError, struct.error, RecursionError):
        reply = {"ok": False}
    body = json.dumps(reply).encode()
    sink.write(struct.pack("<I", len(body)) + body)
    sink.flush()


def firefox_request(args, executable):
    # Firefox supplies the absolute host manifest path followed by the extension ID.
    if len(args) != 2 or args[1] != FIREFOX_ID:
        return False
    expected = Path(executable).resolve().with_name(FIREFOX_MANIFEST)
    return Path(args[0]) == expected


def run(args):
    for browser, suffix in (("chrome", ""), ("firefox", "-firefox")):
        if args in (["--register-catalog" + suffix], ["--remove-catalog" + suffix]):
            configure(args[0].startswith("--register-"), browser)
            return 0
    if not args or (args[0] != ORIGIN and not firefox_request(args, sys.executable)):
        return 1
    # Browsers supply pipes even for a windowed executable. Prefer the existing
    # streams so closing a second wrapper cannot invalidate Python's stdout.
    if sys.stdin is not None and sys.stdout is not None:
        serve(sys.stdin.buffer, sys.stdout.buffer)
        return 0
    # The windowed bootloader can also leave the Python streams unset.
    import ctypes
    import msvcrt
    import _winapi
    get_handle = ctypes.windll.kernel32.GetStdHandle
    get_handle.restype = ctypes.c_void_p
    def pipe(number, mode):
        handle = get_handle(number)
        if not handle or handle == ctypes.c_void_p(-1).value:
            raise OSError("Missing browser pipe")
        process = _winapi.GetCurrentProcess()
        duplicate = _winapi.DuplicateHandle(process, handle, process, 0, False, _winapi.DUPLICATE_SAME_ACCESS)
        return os.fdopen(msvcrt.open_osfhandle(duplicate, os.O_BINARY | mode), "rb" if mode == os.O_RDONLY else "wb")
    with pipe(-10, os.O_RDONLY) as source, pipe(-11, os.O_WRONLY) as sink:
        serve(source, sink)
    return 0
