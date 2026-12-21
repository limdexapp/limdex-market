import io
import json
from pathlib import Path
import struct
import tempfile
import unittest

from core import catalog_host as host


class Registry:
    HKEY_CURRENT_USER = REG_SZ = 1

    def __init__(self):
        self.current = None

    def QueryValue(self, root, key):
        if self.current is None:
            raise FileNotFoundError
        return self.current

    def SetValue(self, root, key, kind, value):
        self.current = value

    def DeleteKey(self, root, key):
        self.current = None


class CatalogTests(unittest.TestCase):
    def test_registration(self):
        registry = Registry()
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder, "RolimonsApp.exe")
            exe.touch()
            host.registration(True, exe, registry)
            manifest = Path(registry.current)
            self.assertEqual(json.loads(manifest.read_text())["allowed_origins"], [host.ORIGIN])
            host.registration(True, exe, registry)
            host.registration(False, exe, registry)
            self.assertFalse(manifest.exists())
            self.assertIsNone(registry.current)
            registry.current = str(exe.with_name("other.json"))
            for enabled in (True, False):
                with self.assertRaises(ValueError):
                    host.registration(enabled, exe, registry)

    def test_firefox_registration_and_origin(self):
        registry = Registry()
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder, "RolimonsApp.exe")
            exe.touch()
            host.registration(True, exe, registry, "firefox")
            manifest = Path(registry.current)
            spec = json.loads(manifest.read_text())
            self.assertEqual(spec["allowed_extensions"], ["catalog@limdex.app"])
            self.assertNotIn("allowed_origins", spec)
            self.assertEqual(spec["path"], str(exe.resolve(strict=True)))
            self.assertTrue(host.firefox_request([str(manifest), host.FIREFOX_ID], exe))
            self.assertFalse(host.firefox_request([str(manifest), "other@limdex.app"], exe))
            self.assertFalse(host.firefox_request([str(exe), host.FIREFOX_ID], exe))
            self.assertFalse(host.firefox_request([str(manifest), host.FIREFOX_ID, "extra"], exe))
            self.assertNotEqual(host.REGISTRY, host.FIREFOX_REGISTRY)
            self.assertNotEqual(manifest.name, host.NAME + ".json")
            host.registration(False, exe, registry, "firefox")
            self.assertFalse(manifest.exists())
            self.assertIsNone(registry.current)
            with self.assertRaises(ValueError):
                host.registration(True, exe, registry, "unsupported")

    def test_one_way_staging(self):
        saved = []
        def save(selection):
            print("Simulate first-run diagnostics")
            saved.append(selection)
        for data in ({"action": "ping"}, {"action": "stage", "ids": [3, 9], "filters": {"rcf_custom_sellers_min": "2"}}):
            raw = json.dumps(data).encode()
            result = io.BytesIO()
            host.serve(io.BytesIO(struct.pack("<I", len(raw)) + raw), result, save)
            body = result.getvalue()
            self.assertEqual(struct.unpack("<I", body[:4])[0], len(body)-4)
            self.assertTrue(json.loads(body[4:])["ok"])
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["ids"], [3, 9])
        self.assertEqual(set(saved[0]), {"ids", "filters", "saved_at"})

    def test_malformed_input(self):
        for values in ({"ids":[]}, {"ids":[True]}, {"ids":[-1]}, {"ids":[2**53]},
                       {"filters":{"other":"1"}}, {"filters":{"rcf_drop_cfg":"{}"}},
                       {"filters":{"rcf_deleted_items":"false"}}, {"action":"load"}):
            with self.assertRaises(ValueError):
                host.handle({"action":"stage", "ids":[8], "filters":{}, **values}, self.fail)
        self.assertEqual(host.run(["chrome-extension://not-authorized/"]), 1)
        for raw in (b"", struct.pack("<I", 2**30), struct.pack("<I", 12) + b"{}"):
            sink = io.BytesIO()
            host.serve(io.BytesIO(raw), sink, self.fail)
            self.assertEqual(json.loads(sink.getvalue()[4:]), {"ok": False})
