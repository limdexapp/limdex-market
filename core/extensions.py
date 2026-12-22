"""Browser hints and app-scoped extension status for presentation."""
from datetime import datetime
import json
from pathlib import Path
import re
from threading import Lock
from time import monotonic, time


NAMES = ("catalog", "adurite", "credentials")
LIFETIME = 135
CREDENTIAL_STATUS_SUFFIX = ".credential-sync-status.json"
CREDENTIAL_STATUS_LIFETIME = 150
CREDENTIAL_PROVIDERS = ("roblox", "rolimons", "routility", "adurite")
_UTC_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
_seen = {}
_lock = Lock()


def announce(name):
    if name not in NAMES:
        raise ValueError("Unknown extension")
    with _lock:
        _seen[name] = monotonic()


def connected(name):
    with _lock:
        last = _seen.get(name)
        return last is not None and monotonic() - last < LIFETIME


def _timestamp(value, now):
    if not isinstance(value, str) or not _UTC_TIMESTAMP.fullmatch(value):
        return None
    try:
        stamp = int(datetime.fromisoformat(value).timestamp())
    except (ValueError, OverflowError, OSError):
        return None
    return stamp if 0 < stamp <= now else None


def credential_status(config_path):
    """Read only the status emitted for this specific Market installation."""
    path = Path(config_path)
    path = path.with_name(path.name + CREDENTIAL_STATUS_SUFFIX)
    try:
        if not path.is_file() or path.is_symlink():
            return {}
        with path.open("rb") as source:
            raw = source.read(1025)
        if len(raw) > 1024:
            return {}
        record = json.loads(raw)
    except (OSError, ValueError, RecursionError):
        return {}
    if (not isinstance(record, dict) or type(record.get("version")) is not int
            or record["version"] != 1):
        return {}
    now = int(time())
    browser = _timestamp(record.get("browser_seen_at"), now)
    checked = _timestamp(record.get("connection_checked_at"), now)
    status = {}
    if browser is not None and now - browser < CREDENTIAL_STATUS_LIFETIME:
        status["credentials"] = True
        if checked is not None and now - checked < CREDENTIAL_STATUS_LIFETIME:
            status["credentialsConnection"] = True
    saved = record.get("last_success")
    if isinstance(saved, dict):
        successes = {provider: stamp for provider in CREDENTIAL_PROVIDERS
                     if (stamp := _timestamp(saved.get(provider), now)) is not None}
        if successes:
            status["credentialLastSync"] = successes
    return status
