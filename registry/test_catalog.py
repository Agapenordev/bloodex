import hashlib
import io
import json
import unittest
import zlib
from unittest.mock import patch
from urllib.error import HTTPError

import catalog


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.app = dict(name="sample", repo="owner/sample", version="1", kind="CLI",
                        group="Files", summary="Find files.", alternative="find • fd",
                        instead="fd", note="Run in a folder.", example="sample",
                        asset="sample.tar.gz", folder="bin/", sha="a" * 64)

    def test_build(self):
        index = json.loads(catalog.build(8))
        self.assertEqual(index["revision"], 8)
        self.assertTrue(any(a["name"] == "timbre-blood" for a in index["apps"]))

    def test_unsafe_fields(self):
        catalog.validate(self.app)
        with self.assertRaises(ValueError):
            catalog.validate({**self.app, "asset": "sample", "folder": "", "bundle": True})
        for key, value in (("name", "../app"), ("folder", "bin/../"), ("repo", "a/b/c"),
                           ("guide", "file:///etc"), ("sha", "x" * 64), ("asset", "--help")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                catalog.validate({**self.app, key: value})

    @patch("catalog.github")
    def test_public_and_digest(self, github):
        github.side_effect = HTTPError("", 404, "Not Found", None, None)
        with self.assertRaises(HTTPError):
            catalog.check_release({**self.app, "guide": "https://github.com/owner/sample"})
        release = {"assets": [{"name": "sample.tar.gz", "size": 512, "digest": "sha256:" + self.app["sha"]}]}
        github.side_effect = [{}, release, {}, release]
        catalog.check_release(self.app)
        self.app["sha"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "digest"):
            catalog.check_release(self.app)

    @patch("catalog.urllib.request.urlopen")
    def test_anomaly_files_are_checked_themselves(self, urlopen):
        app = {**self.app, "repo": "", "asset": "", "folder": "", "sha": hashlib.sha256(b"program").hexdigest()}
        urlopen.return_value.__enter__.side_effect = lambda: io.BytesIO(b"program")
        catalog.check_release(app, submitted=False)
        self.assertEqual(urlopen.call_args[0][0], f"https://anoma.ly/release/sample/files/{app['sha']}/sample-1-linux-x64-baseline.tar.gz")
        with self.assertRaisesRegex(ValueError, "digest"):
            catalog.check_release({**app, "sha": "b" * 64}, submitted=False)

    @patch.dict("os.environ", {"GH_TOKEN": "secret"})
    @patch("catalog.urllib.request.urlopen")
    def test_signed_in_requests(self, urlopen):
        urlopen.return_value.__enter__.return_value = io.StringIO("{}")
        catalog.github("owner/sample")
        self.assertEqual(urlopen.call_args[0][0].get_header("Authorization"), "Bearer secret")

    def test_old_apps_get_the_list_they_understand(self):
        feed = catalog.build(3)
        new, old, oldest = json.loads(feed), json.loads(catalog.for_old_apps(feed)), json.loads(catalog.for_old_apps(feed, bundles=False))
        self.assertEqual((new["schema"], old["schema"], oldest["schema"]), (2, 1, 1))
        reserved = set(catalog.names_in("reserved.txt"))
        names = [a["name"] for a in old["apps"]]
        self.assertTrue(names and not reserved & set(names))
        self.assertEqual(names, [a["name"] for a in oldest["apps"]])
        self.assertTrue(next(a for a in old["apps"] if a["name"] == "bloodmotion")["bundle"])
        self.assertEqual(next(a for a in oldest["apps"] if a["name"] == "bloodmotion")["guide"], "https://github.com/bikinmotion/bloodmotion")
        for app in old["apps"] + oldest["apps"]:
            app.pop("icon", None)
            app.pop("screenshot", None)
            catalog.validate(app)

    def test_only_maintainers_can_link_anywhere(self):
        guide = {**self.app, "guide": "https://example.org/setup", "version": "", "asset": "", "folder": "", "sha": ""}
        ours = {**self.app, "repo": "", "asset": "", "folder": ""}
        for app in (guide, ours):
            catalog.validate(app, submitted=False)
            with self.assertRaises(ValueError):
                catalog.validate(app)
        with self.assertRaises(ValueError):
            catalog.validate({**guide, "guide": "file:///etc"}, submitted=False)

    def test_featured(self):
        featured = json.loads((catalog.ROOT / "featured.json").read_text())
        apps = json.loads(catalog.build(1))["apps"]
        catalog.check_featured(featured, apps)
        shelf = featured["shelves"][0]
        for change in ({"hero": ["bloodshot", "switchblade", "no-such-app"]}, {"hero": ["bloodshot"]}, {"hero": ["bloodshot", "switchblade", "bgrep"]}, {"shelves": [shelf, shelf]},
                       {"shelves": [{**shelf, "auto": "new"}]}, {"shelves": [{**shelf, "look": "big"}]}, {"shelves": [{"title": "Surprise", "auto": "random"}]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                catalog.check_featured({**featured, **change}, apps)

    @patch.dict("os.environ", {"GH_TOKEN": "secret"})
    @patch("catalog.urllib.request.urlopen")
    def test_saved_numbers_stay_when_github_is_away(self, urlopen):
        urlopen.side_effect = HTTPError("", 502, "Bad Gateway", None, None)
        with patch("sys.stderr", io.StringIO()):
            rows = catalog.stats([{"repo": "anomalyco/bloodshot"}])
        self.assertEqual([row["repo"] for row in rows], ["anomalyco/bloodshot"])

    def test_icons(self):
        def part(kind, data):
            return len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")

        def png(width, height):
            head = part(b"IHDR", width.to_bytes(4, "big") + height.to_bytes(4, "big") + b"\x08\x06\0\0\0")
            return b"\x89PNG\r\n\x1a\n" + head + part(b"IDAT", b"picture") + part(b"IEND", b"")

        good = png(256, 256)
        catalog.check_icon(good)
        for bad in (b"", b"<svg/>", png(256, 200), png(64, 64), png(4096, 4096), good[:-4], good + b"extra", good.replace(b"picture", b"Picture"), good + b"x" * 200000):
            with self.subTest(bad=bad[:40]), self.assertRaises(ValueError):
                catalog.check_icon(bad)
        app = next(a for a in json.loads(catalog.build(1))["apps"] if a["name"] == "bloodmotion")
        self.assertEqual(app["icon"], hashlib.sha256((catalog.ROOT / "icons/bloodmotion.png").read_bytes()).hexdigest())

    def test_screenshots(self):
        def jpeg(width, height, sof=b"\xc0"):
            size = height.to_bytes(2, "big") + width.to_bytes(2, "big")
            return b"\xff\xd8\xff\xe0\0\x04ab\xff" + sof + b"\0\x0b\x08" + size + b"\x01\x01\x11\0\xff\xda\0\x08\x01\x01\0\0\x3f\0picture\xff\xd9"

        for good in (jpeg(1280, 800), jpeg(1280, 800, b"\xc2"), jpeg(640, 960)):
            catalog.check_screenshot(good, ".jpg")
        good = jpeg(1280, 800)
        for bad in (b"", b"\xff\xd8\xff\xd9", b"<svg/>", good[:30], good[:-1], good + b"extra", jpeg(320, 200), jpeg(5000, 3000), jpeg(800, 1600), jpeg(2000, 100),
                    good.replace(b"picture", b"p" * 1024**2)):
            with self.subTest(bad=bad[:40]), self.assertRaises(ValueError):
                catalog.check_screenshot(bad, ".jpg")
        for data, kind in ((good, ".png"), ((catalog.ROOT / "icons/bloodmotion.png").read_bytes(), ".png")):
            with self.assertRaises(ValueError):
                catalog.check_screenshot(data, kind)
        app = next(a for a in json.loads(catalog.build(1))["apps"] if a["name"] == "veintap")
        self.assertEqual(app["screenshot"], hashlib.sha256((catalog.ROOT / "screenshots/veintap.jpg").read_bytes()).hexdigest() + ".jpg")

    @patch("catalog.subprocess.check_output")
    def test_icon_goes_with_its_project(self, diff):
        for files in (b"registry/icons/bloodmotion.png\0", b"registry/apps/bloodmotion.json\0registry/icons/bloodmotion.png\0registry/screenshots/bloodmotion.jpg\0"):
            diff.return_value = files
            self.assertEqual(catalog.changed_apps("base", True), [catalog.ROOT / "apps/bloodmotion.json"])

    @patch("catalog.subprocess.check_output")
    def test_only_one_manifest_per_submission(self, diff):
        app = b"registry/apps/timbre-blood.json\0"
        diff.return_value = app
        self.assertEqual(catalog.changed_apps("base", True), [catalog.ROOT / "apps/timbre-blood.json"])
        for extra in (b"registry/catalog.py\0", b"registry/icons/other.png\0", b"registry/icons/timbre-blood.svg\0", b"registry/screenshots/other.jpg\0", b"registry/screenshots/timbre-blood.gif\0"):
            diff.return_value = app + extra
            with self.assertRaisesRegex(ValueError, "one project"):
                catalog.changed_apps("base", True)
        self.assertEqual(catalog.changed_apps("base", False), [catalog.ROOT / "apps/timbre-blood.json"])
