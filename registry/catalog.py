"""Build the Bloodex feed from reviewed manifests. Python 3.10+, stdlib only."""
import base64
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = "Agapenordev/bloodex"
BADGE = f"[![Listed on Bloodex](https://img.shields.io/badge/Listed_on-Bloodex-d3263f)](https://github.com/{REPO})"
REQUIRED = {"name", "repo", "kind", "group", "summary", "note", "alternative", "instead", "version", "example"}
OPTIONAL = {"features", "title", "guide", "asset", "folder", "sha", "output", "familiar"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def component(text):
    return re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,159}", text)


def plain(text, limit):
    return text.strip() and text.isprintable() and len(text.encode()) <= limit


def validate(app):
    require(isinstance(app, dict), "Expected a JSON object")
    invalid = (REQUIRED - app.keys()) | (app.keys() - REQUIRED - OPTIONAL)
    require(not invalid, f"Missing or unknown fields: {invalid}")
    require(all(isinstance(v, str) for k, v in app.items() if k not in {"features", "familiar"}), "Expected text fields")
    require(isinstance(app.get("familiar", False), bool), "Invalid familiar flag")
    require(re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,31}", app["name"]), "Invalid name")
    parts = app["repo"].split("/")
    require(len(parts) == 2 and all(map(component, parts)), "Expected owner/repository")
    require(app["kind"] in {"Desktop", "CLI", "Source", "Library", "Toolkit", "Web app"}, "Invalid kind")
    require(app["group"] in {"Desktop", "Files", "Text", "Data", "Dev", "Media", "System"}, "Invalid group")
    for field, limit in {"summary": 120, "note": 800, "instead": 32, "alternative": 160, "title": 32, "example": 160}.items():
        if field in {"title", "example"} and not app.get(field):
            continue
        require(plain(app[field], limit), f"{field} must be readable text, up to {limit} bytes")
    require(app["instead"] in app["alternative"].split(" • ") and "/" not in app["alternative"], "Invalid alternative")
    features = app.get("features", [])
    require(isinstance(features, list) and len(features) <= 6 and all(isinstance(s, str) and plain(s, 140) for s in features), "Invalid features")
    require(len(app.get("output", "").encode()) <= 1500, "Output too long")
    if app.get("guide"):
        root = f"https://github.com/{app['repo']}"
        urls = {root, root + "#install", root + "#readme"}
        if app["kind"] == "Web app":
            urls.add(f"https://{parts[0]}.github.io/{parts[1]}/")
        require(app["guide"] in urls and not any(app.get(k) for k in ("version", "asset", "sha", "folder")), "Invalid guide or release fields on guide")
        return
    require(app["kind"] in {"Desktop", "CLI"} and component(app["version"]) and len(app["version"]) <= 48, "Invalid release version or kind")
    require(component(app.get("asset", "")) and re.fullmatch("[a-f0-9]{64}", app.get("sha", "")), "Expected release filename and SHA-256")
    folder = app.get("folder", "")
    if folder:
        require(app["asset"].endswith(".tar.gz") and len(folder) <= 200 and folder.endswith("/") and all(map(component, folder[:-1].split("/"))), "Invalid archive folder")


def github(path):
    request = urllib.request.Request("https://api.github.com/repos/" + path)
    with urllib.request.urlopen(request, timeout=15) as result:
        return json.load(result)


def check_submission(app):
    repo = app["repo"]
    readme = base64.b64decode(github(repo + "/readme")["content"]).decode()
    require(BADGE in readme, f"Add this badge to the default branch README first:\n{BADGE}")
    if not app.get("guide"):
        release = github(f"{repo}/releases/tags/v{app['version']}")
        asset = next((a for a in release["assets"] if a["name"] == app["asset"]), None)
        require(asset and asset.get("digest") == "sha256:" + app["sha"], "GitHub release asset or digest mismatch")
        bundle = app["kind"] == "Desktop" and app["asset"].endswith(".tar.gz")
        require(asset["size"] <= (64 if bundle else 32) * 1024**2, "Asset exceeds download limit")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key")
    return obj


def build(revision, submissions=()):
    seen = set((ROOT / "reserved.txt").read_text().splitlines())
    apps = []
    for path in sorted((ROOT / "apps").iterdir()):
        require(not path.is_symlink() and path.is_file() and path.stat().st_size <= 16384, f"Invalid file {path.name}")
        app = json.loads(path.read_text(), object_pairs_hook=unique)
        validate(app)
        name = app["name"]
        require(path.name == name + ".json" and name not in seen, f"Duplicate or mismatched name {name}")
        seen.add(name)
        if path in submissions:
            check_submission(app)
        apps.append(app)
    feed = json.dumps(dict(schema=1, revision=revision, apps=apps), ensure_ascii=False, separators=(",", ":")).encode()
    require(len(feed) <= 2097152 and len(apps) <= 2000, "Registry exceeds client limits")
    return feed


def changed_apps(base, single):
    command = ["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD"]
    files = subprocess.check_output(command, cwd=ROOT.parent).decode().split("\0")[:-1]
    paths = [ROOT.parent / f for f in files if re.fullmatch(r"registry/apps/[a-z0-9._-]+\.json", f)]
    if single:
        require(len(files) == len(paths) == 1 and paths[0].is_file(), "Submit exactly one app manifest")
    return paths


if __name__ == "__main__":
    submissions = []
    if sys.argv[1:] == ["--publish"]:
        base = os.getenv("BEFORE")
        if base and base != "0" * 40:
            submissions = changed_apps(base, False)
    elif len(sys.argv) > 1:
        submissions = changed_apps(sys.argv[1], True)
    # Apps ignore a catalog older than the one they have. The offset keeps this above the numbers
    # published from the project's first repository, which some people still have saved.
    revision = 100 + int(os.getenv("GITHUB_RUN_NUMBER", "0")) if "--publish" in sys.argv else 1
    sys.stdout.buffer.write(build(revision, submissions))
