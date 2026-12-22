"""Package an Adurite Helper browser edition from the committed Market files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ICONS = {str(size): f"icon{size}.png" for size in (16, 32, 48, 128)}
FILES = ("manifest.json", "content.js", "presence.js", "README.md", *ICONS.values())


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def validate_manifest(manifest):
    if (set(manifest) != {"manifest_version", "name", "description", "version", "content_scripts",
                             "permissions", "background", "content_security_policy", "icons", "action"}
            or manifest["icons"] != ICONS
            or manifest["action"] != {"default_title": manifest["name"], "default_icon": ICONS}
            or manifest["content_security_policy"] != {
                "extension_pages": "script-src 'self'; object-src 'self'; connect-src 'self' "
                                   "http://127.0.0.1:5100/api/extensions/presence/adurite"}
            or manifest["permissions"] != ["alarms"]
            or manifest["background"] != {"service_worker": "presence.js"}
            or manifest["manifest_version"] != 3 or manifest["content_scripts"] != [
                {"matches": ["https://adurite.com/"], "js": ["content.js"], "run_at": "document_start"}
            ]):
        raise ValueError("Review the Adurite Helper manifest and its permissions before packaging")


def firefox_manifest(chrome_manifest):
    return dict(chrome_manifest, background={"scripts": ["presence.js"]}, incognito="not_allowed",
                browser_specific_settings={"gecko": {
                    "id": "adurite-helper@limdex.app",
                    "strict_min_version": "140.0",
                    "data_collection_permissions": {"required": ["none"]},
                }})


def package(browser="chrome"):
    if git("status", "--porcelain", "--untracked-files=all").strip():
        raise SystemExit("Use a clean Market checkout")
    revision = git("rev-parse", "HEAD").decode().strip()
    contents = {name: git("show", f"{revision}:adurite-extension/{name}") for name in FILES}
    contents["LICENSE"] = git("show", revision + ":LICENSE")
    manifest = json.loads(contents["manifest.json"])
    validate_manifest(manifest)
    name = "adurite-helper.zip"
    if browser == "firefox":
        manifest = firefox_manifest(manifest)
        contents["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
        contents["README.md"] = git("show", f"{revision}:adurite-extension/FIREFOX.md")
        name = f"adurite-helper-firefox-{manifest['version']}.zip"
    meta = {"commit": revision, "version": manifest["version"],
            "files": {name: sha256(data).hexdigest() for name, data in contents.items()}}
    contents["BUILD.json"] = (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode()
    output = ROOT / "build" / name
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w") as archive:
        for name, data in sorted(contents.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED)
    with ZipFile(output) as archive:
        if (archive.testzip() or archive.namelist() != sorted(contents)
                or any(archive.read(name) != data for name, data in contents.items())):
            raise ValueError("Unexpected extension ZIP contents")
    digest = sha256(output.read_bytes()).hexdigest()
    output.with_suffix(".zip.sha256").write_bytes(f"{digest}  {output.name}\n".encode())
    print(output.name, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", choices=("chrome", "firefox"), default="chrome")
    package(parser.parse_args().browser)
