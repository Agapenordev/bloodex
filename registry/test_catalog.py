import io
import json
import unittest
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
        for key, value in (("name", "../app"), ("folder", "bin/../"), ("repo", "a/b/c"),
                           ("guide", "file:///etc"), ("sha", "x" * 64), ("asset", "--help")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                catalog.validate({**self.app, key: value})

    @patch("catalog.github")
    def test_public_and_digest(self, github):
        github.side_effect = HTTPError("", 404, "Not Found", None, None)
        with self.assertRaises(HTTPError):
            catalog.check_submission({**self.app, "guide": "https://github.com/owner/sample"})
        release = {"assets": [{"name": "sample.tar.gz", "size": 512, "digest": "sha256:" + self.app["sha"]}]}
        github.side_effect = [{}, release, {}, release]
        catalog.check_submission(self.app)
        self.app["sha"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "digest"):
            catalog.check_submission(self.app)

    @patch.dict("os.environ", {"GH_TOKEN": "secret"})
    @patch("catalog.urllib.request.urlopen")
    def test_signed_in_requests(self, urlopen):
        urlopen.return_value.__enter__.return_value = io.StringIO("{}")
        catalog.github("owner/sample")
        self.assertEqual(urlopen.call_args[0][0].get_header("Authorization"), "Bearer secret")

    @patch("catalog.subprocess.check_output")
    def test_only_one_manifest_per_submission(self, diff):
        app = b"registry/apps/timbre-blood.json\0"
        diff.return_value = app
        self.assertEqual(catalog.changed_apps("base", True), [catalog.ROOT / "apps/timbre-blood.json"])
        diff.return_value = app + b"registry/catalog.py\0"
        with self.assertRaisesRegex(ValueError, "exactly one"):
            catalog.changed_apps("base", True)
        self.assertEqual(catalog.changed_apps("base", False), [catalog.ROOT / "apps/timbre-blood.json"])
