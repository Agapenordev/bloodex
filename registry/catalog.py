"""Build the Bloodex feed from reviewed manifests. Python 3.10+, stdlib only."""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT.parent / "assets"
REQUIRED = {"name", "repo", "kind", "group", "summary", "note", "alternative", "instead", "version", "example"}
OPTIONAL = {"about", "topic", "features", "title", "guide", "asset", "folder", "sha", "output", "familiar", "bundle"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def component(text):
    return re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,159}", text)


def plain(text, limit):
    return text.strip() and text.isprintable() and len(text.encode()) <= limit


def validate(app, submitted=True):
    """Submissions follow stricter rules than projects the maintainers add, which can link anywhere and come from Anomaly's own releases."""
    require(isinstance(app, dict), "Expected a JSON object")
    invalid = (REQUIRED - app.keys()) | (app.keys() - REQUIRED - OPTIONAL)
    require(not invalid, f"Missing or unknown fields: {invalid}")
    require(all(isinstance(v, str) for k, v in app.items() if k not in {"features", "familiar", "bundle"}), "Expected text fields")
    for flag in ("familiar", "bundle"):
        require(isinstance(app.get(flag, False), bool), f"Invalid {flag} flag")
    require(re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,31}", app["name"]), "Invalid name")
    parts = app["repo"].split("/")
    require(len(parts) == 2 and all(map(component, parts)) or not submitted and not app["repo"], "Expected owner/repository")
    require(app["kind"] in {"Desktop", "CLI", "Source", "Library", "Toolkit", "Web app"}, "Invalid kind")
    require(app["group"] in {"Desktop", "Files", "Text", "Data", "Dev", "Media", "System"}, "Invalid group")
    for field, limit in {"summary": 120, "note": 800, "instead": 32, "alternative": 160, "title": 32, "example": 160, "about": 600, "topic": 32}.items():
        if field in {"title", "example", "about", "topic"} and not app.get(field):
            continue
        require(plain(app[field], limit), f"{field} must be readable text, up to {limit} bytes")
    require((not submitted or app["instead"] in app["alternative"].split(" • ")) and "/" not in app["alternative"], "Invalid alternative")
    features = app.get("features", [])
    require(isinstance(features, list) and len(features) <= 6 and all(isinstance(s, str) and plain(s, 140) for s in features), "Invalid features")
    require(len(app.get("output", "").encode()) <= 1500, "Output too long")
    if app.get("guide"):
        empty = not any(app.get(k) for k in ("version", "asset", "sha", "folder", "bundle"))
        if not submitted:
            require(app["guide"].startswith("https://") and plain(app["guide"], 200) and " " not in app["guide"] and empty, "Invalid guide or release fields on guide")
            return
        root = f"https://github.com/{app['repo']}"
        urls = {root, root + "#install", root + "#readme"}
        if app["kind"] == "Web app":
            urls.add(f"https://{parts[0]}.github.io/{parts[1]}/")
        require(app["guide"] in urls and empty, "Invalid guide or release fields on guide")
        return
    require(app["kind"] in {"Desktop", "CLI"} and component(app["version"]) and len(app["version"]) <= 48, "Invalid release version or kind")
    require((component(app.get("asset", "")) or not app["repo"] and not app.get("asset")) and re.fullmatch("[a-f0-9]{64}", app.get("sha", "")), "Expected release filename and SHA-256")
    require(not app.get("bundle") or app["asset"].endswith(".tar.gz"), "A bundle must be a tar.gz archive")
    folder = app.get("folder", "")
    if folder:
        require(app["asset"].endswith(".tar.gz") and len(folder) <= 200 and folder.endswith("/") and all(map(component, folder[:-1].split("/"))), "Invalid archive folder")


def png_size(data):
    require(data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR", "Expected a PNG picture")
    at, kind = 8, b""
    while kind != b"IEND":
        size, kind = int.from_bytes(data[at:at + 4], "big"), data[at + 4:at + 8]
        end = at + 8 + size
        require(end + 4 <= len(data) and zlib.crc32(data[at + 4:end]) == int.from_bytes(data[end:end + 4], "big"), "The picture is damaged")
        at = end + 4
    require(at == len(data), "The picture file has extra data after the picture")
    return tuple(int.from_bytes(data[i:i + 4], "big") for i in (16, 20))


def jpeg_size(data):
    require(data[:2] == b"\xff\xd8" and data[-2:] == b"\xff\xd9", "Expected a JPEG picture")
    at, size = 2, None
    while size is None or data[at + 1] != 0xDA:  # the picture itself starts at DA
        require(at + 9 <= len(data) and data[at] == 0xFF, "The picture is damaged")
        if data[at + 1] in (0xC0, 0xC1, 0xC2):
            size = int.from_bytes(data[at + 7:at + 9], "big"), int.from_bytes(data[at + 5:at + 7], "big")
        at += 2 + int.from_bytes(data[at + 2:at + 4], "big")
        require(at + 2 <= len(data), "The picture is damaged")
    return size


def check_icon(data):
    require(len(data) <= 100 * 1024, "An icon can be up to 100 KB")
    width, height = png_size(data)
    require(width == height and 128 <= width <= 512, "An icon must be square, 128 to 512 pixels wide")


def check_screenshot(data, kind):
    require(len(data) <= 1024**2, "A screenshot can be up to 1 MB")
    width, height = png_size(data) if kind == ".png" else jpeg_size(data)
    require(640 <= width <= 2560 and width / 4 <= height <= width * 1.5, "A screenshot must be 640 to 2560 pixels wide, and not much taller than wide")


def github(path):
    request = urllib.request.Request("https://api.github.com/repos/" + path)
    if token := os.getenv("GH_TOKEN"):  # anonymous requests from GitHub's shared runners hit the rate limit
        request.add_unredirected_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(request, timeout=15) as result:
        return json.load(result)


def check_release(app, submitted=True):
    repo = app["repo"]
    if not repo:
        if not app.get("guide"):
            # Anomaly's index only lists the newest version, and the pinned one may be older, so this asks for the file itself.
            url = f"https://anoma.ly/release/{app['name']}/files/{app['sha']}/{app.get('asset') or '{name}-{version}-linux-x64-baseline.tar.gz'.format(**app)}"
            with urllib.request.urlopen(url, timeout=30) as result:
                require(hashlib.sha256(result.read(32 * 1024**2)).hexdigest() == app["sha"], "Anomaly release or digest mismatch")
        return
    github(repo)  # fails unless the project is public
    if not app.get("guide"):
        release = github(f"{repo}/releases/tags/v{app['version']}")
        asset = next((a for a in release["assets"] if a["name"] == app["asset"]), None)
        require(asset and asset.get("digest") == "sha256:" + app["sha"], "GitHub release asset or digest mismatch")
        bundle = (app["kind"] == "Desktop" or app.get("bundle")) and app["asset"].endswith(".tar.gz")
        require(asset["size"] <= ((64 if submitted else 128) if bundle else 32) * 1024**2, "Asset exceeds download limit")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key")
    return obj


def names_in(file):
    return (ROOT / file).read_text().split()


def in_order(paths):
    """Projects as listed in order.txt, then the others by the day they were added, so the newest come last."""
    place = {name: n for n, name in enumerate(names_in("order.txt"))}
    log = subprocess.run(["git", "log", "--diff-filter=A", "--no-renames", "--format=@%ct", "--name-only", "--", "apps"], cwd=ROOT, capture_output=True, text=True).stdout
    added, when = {}, 0
    for line in log.splitlines():
        if line.startswith("@"):
            when = int(line[1:])
        elif line:
            added[Path(line).stem] = when
    return sorted(paths, key=lambda path: (place.get(path.stem, len(place)), added.get(path.stem, 2**40), path.name))


QUERY = """nameWithOwner stargazerCount licenseInfo{spdxId} pushedAt createdAt forkCount homepageUrl issues(states:OPEN){totalCount}
releases{totalCount} latestRelease{tagName publishedAt}"""


def read_stats(repos):
    """Stars, licenses and release dates from GitHub."""
    rows = {}
    for start in range(0, len(repos), 40):
        query = "".join("r%d:repository(owner:%s,name:%s){%s}" % (i, *map(json.dumps, repo.split("/")), QUERY) for i, repo in enumerate(repos[start:start + 40]))
        request = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": "{" + query + "}"}).encode())
        request.add_unredirected_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
        with urllib.request.urlopen(request, timeout=30) as result:
            found = json.load(result)["data"]
        for i, repo in enumerate(repos[start:start + 40]):
            if r := found[f"r{i}"]:
                latest = r["latestRelease"] or {}
                rows[repo.lower()] = dict(
                    repo=repo, stars=r["stargazerCount"], license=(r["licenseInfo"] or {}).get("spdxId") or "", pushed=(r["pushedAt"] or "")[:10],
                    latest=latest.get("tagName") or "", published=(latest.get("publishedAt") or "")[:10], forks=r["forkCount"], issues=r["issues"]["totalCount"],
                    created=r["createdAt"][:10], releases=r["releases"]["totalCount"], site=r["homepageUrl"] or "")
    return rows


def stats(apps):
    """The numbers saved in assets/github.json, with today's over them when GitHub can be asked."""
    rows = {row["repo"].lower(): row for row in json.loads((ASSETS / "github.json").read_text())}
    repos = sorted({app["repo"] or "anomalyco/blood" for app in apps}, key=str.lower)
    if os.getenv("GH_TOKEN"):
        try:
            rows |= read_stats(repos)
        except (OSError, KeyError, TypeError, ValueError) as error:
            print(f"Keeping the saved project numbers: {error}", file=sys.stderr)
    return [rows[repo.lower()] for repo in repos if repo.lower() in rows]


def check_featured(featured, apps):
    """Everything in featured.json has to name a listed project, and a spot with a picture needs a project that has one."""
    known = {app["name"] for app in apps}
    drawn = {path.stem for folder in (ROOT / "screenshots", ASSETS / "previews") for path in folder.iterdir()}

    def check(where, names, pictures=False):
        require(isinstance(names, list) and names and all(isinstance(n, str) for n in names) and len(set(names)) == len(names), f"{where}: expected a list of different names")
        require(not set(names) - known, f"{where}: no project called {sorted(set(names) - known)}")
        require(not pictures or not set(names) - drawn, f"{where}: no screenshot for {sorted(set(names) - drawn)}")

    require(featured.keys() == {"hero", "shelves", "website"}, "featured.json needs hero, shelves and website")
    check("hero", featured["hero"], True)
    require(3 <= len(featured["hero"]) <= 12, "hero: list 3 to 12 projects")
    titles = [shelf.get("title") for shelf in featured["shelves"]]
    require(1 <= len(titles) <= 12 and len(set(titles)) == len(titles), "shelves: use 1 to 12 shelves with different titles")
    for shelf in featured["shelves"]:
        title = shelf.get("title")
        require(isinstance(title, str) and plain(title, 40) and not shelf.keys() - {"title", "look", "auto", "apps"}, f"Invalid shelf {title}")
        require(shelf.get("look", "cards") in {"cards", "pictures", "list"}, f"{title}: look is cards, pictures or list")
        require(("auto" in shelf) != ("apps" in shelf), f"{title}: give it either apps or auto")
        if "apps" in shelf:
            check(title, shelf["apps"], shelf.get("look") == "pictures")
        else:
            require(shelf["auto"] in {"replace", "new", "tools"} and shelf.get("look") != "pictures", f"{title}: auto is replace, new or tools, shown as cards or a list")
    website = featured["website"]
    require(website.keys() == {"swaps", "desktop", "commands", "building", "developers"}, "website: missing or unknown part")
    for part in ("swaps", "desktop", "commands", "building"):
        check(f"website {part}", website[part], part in {"swaps", "desktop"})
    require(len(website["desktop"]) == 6, "website desktop: list 6 projects")
    for shelf in website["developers"]:
        require(shelf.keys() == {"title", "text", "apps"}, "website developers: each part needs a title, text and apps")
        check(shelf["title"], shelf["apps"])


def build(revision, submissions=(), strict=False):
    order, reserved = set(names_in("order.txt")), set(names_in("reserved.txt"))
    apps = []
    icons = {path.name: path for path in (ROOT / "icons").iterdir()}
    shots = {path.name: path for path in (ROOT / "screenshots").iterdir()}
    for path in in_order((ROOT / "apps").iterdir()):
        require(not path.is_symlink() and path.is_file() and path.stat().st_size <= 16384, f"Invalid file {path.name}")
        app = json.loads(path.read_text(), object_pairs_hook=unique)
        try:
            validate(app, strict and path in submissions)
            if path in submissions:
                check_release(app, strict)
        except (ValueError, OSError) as error:
            raise ValueError(f"{path.name}: {error}") from None
        name = app["name"]
        require(path.name == name + ".json" and (name in order or name not in reserved), f"Duplicate or mismatched name {name}")
        icon = icons.pop(name + ".png", None)
        if icon:
            require(not icon.is_symlink() and icon.is_file(), f"Invalid icon {icon.name}")
            data = icon.read_bytes()
            check_icon(data)
            app["icon"] = hashlib.sha256(data).hexdigest()
        for kind in (".jpg", ".png"):
            shot = shots.pop(name + kind, None)
            if shot:
                require("screenshot" not in app, f"{name} has two screenshots. Keep one")
                require(not shot.is_symlink() and shot.is_file(), f"Invalid screenshot {shot.name}")
                data = shot.read_bytes()
                check_screenshot(data, kind)
                app["screenshot"] = hashlib.sha256(data).hexdigest() + kind
        apps.append(app)
    names = {app["name"] for app in apps}
    require(not icons, f"No project for {sorted(icons)}. Name an icon after its project, like my-player.png")
    require(not shots, f"No project for {sorted(shots)}. Name a screenshot after its project, like my-player.png or my-player.jpg")
    require(not order - names, f"order.txt lists projects that are gone: {sorted(order - names)}")
    featured = json.loads((ROOT / "featured.json").read_text(), object_pairs_hook=unique)
    check_featured(featured, apps)
    windows = [build for build in json.loads((ASSETS / "windows.json").read_text()) if build["name"] in names]
    return packed(dict(schema=2, revision=revision, apps=apps, windows=windows, stats=stats(apps), **featured))


def packed(index):
    feed = json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode()
    require(len(feed) <= 2097152 and len(index["apps"]) <= 2000, "Registry exceeds client limits")
    return feed


def for_old_apps(feed, bundles=True):
    """Bloodex 0.1.5 and older carry the first projects themselves, and refuse a list that repeats one or breaks the submission rules.
    0.1.3 and older also can't install a command with its folder, so they get a link to the project."""
    index, reserved = json.loads(feed), set(names_in("reserved.txt"))
    apps = []
    for app in index["apps"]:
        extra = {field: app.pop(field) for field in ("icon", "screenshot") if field in app}
        try:
            require(app["name"] not in reserved, "Already in the program")
            validate(app)
        except ValueError:
            continue
        app |= extra
        if not bundles and app.pop("bundle", False):
            app.update(guide=f"https://github.com/{app['repo']}", version="")
            for field in ("asset", "sha", "folder"):
                app.pop(field, None)
        apps.append(app)
    return packed(dict(schema=1, revision=index["revision"], apps=apps))


def changed_apps(base, single):
    command = ["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD"]
    files = subprocess.check_output(command, cwd=ROOT.parent).decode().split("\0")[:-1]
    found = [re.fullmatch(r"registry/(?:apps/([a-z0-9._-]+)\.json|icons/([a-z0-9._-]+)\.png|screenshots/([a-z0-9._-]+)\.(?:png|jpg))", f) for f in files]
    names = sorted({m[1] or m[2] or m[3] for m in found if m})
    paths = [ROOT / "apps" / (name + ".json") for name in names]
    if single:
        require(all(found) and len(paths) == 1 and paths[0].is_file(), "Submit one project: its app manifest, and its icon and screenshot if it has them")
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
    feed = build(revision, submissions, strict="--publish" not in sys.argv)
    if "--publish" in sys.argv:
        Path("apps.json").write_bytes(feed)
        Path("catalog.json").write_bytes(for_old_apps(feed))
        Path("index.json").write_bytes(for_old_apps(feed, bundles=False))
    else:
        sys.stdout.buffer.write(feed)
