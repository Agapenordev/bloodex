"""Finds the Windows build of every installable project and pins it in assets/windows.json.

Usage: python3 registry/windows.py BLOODEX   (any Bloodex program, asked for its catalog)
Downloads each file once to record its SHA-256 and where the program sits inside the archive.
"""
import concurrent.futures, hashlib, io, json, os, pathlib, re, subprocess, sys, tempfile, zipfile

LIMIT = 134_217_728  # what the app is willing to download
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets/windows.json"
SKIP = re.compile(r"setup|installer|arm64|aarch64|source|notebook|crt|sha256|\.sig$|\.build$|\.gz$|\.msi$|darwin", re.I)


def fetch(url, limit=LIMIT):
    return subprocess.run(["curl", "-qfsSL", "--proto", "=https", "--max-time", "90", "--max-filesize", str(limit), url],
                          check=True, capture_output=True).stdout


def find(app):
    """Version and address of the build to use, or None."""
    if not app["repo"]:
        release = json.loads(fetch(f"https://anoma.ly/release/{app['name']}/cli/stable.json"))["release"]
        file = release["targets"].get("windows-x64")
        return file and (release["version"], "https://anoma.ly" + file["url"])
    listing = subprocess.run(["gh", "api", f"repos/{app['repo']}/releases/tags/v{app['version']}", "--jq", ".assets[].name"],
                             capture_output=True, text=True)
    names = [n for n in listing.stdout.split() if re.search(r"win|\.exe$", n, re.I) and re.search(r"\.(zip|exe)$", n, re.I) and not SKIP.search(n)]
    names.sort(key=lambda n: (not n.endswith(".zip"), len(n)))
    return names and (app["version"], f"https://github.com/{app['repo']}/releases/download/v{app['version']}/{names[0]}")


def program(app, names):
    """The one program in an archive that starts the project."""
    found = [n for n in names if n.lower().endswith(".exe")]
    wanted = [app["name"], app["title"].replace(" ", ""), app["asset"].split("-")[0].split("_")[0]]
    for word in filter(None, wanted):
        for n in found:
            if n.rsplit("/", 1)[-1].lower() == word.lower() + ".exe":
                return n
    return found[0] if len(found) == 1 else None


def pin(app):
    try:
        build = find(app)
        if not build:
            return app["name"], None, "no Windows build"
        version, url = build
        data, asset = fetch(url), url.rsplit("/", 1)[-1]
        path = ""
        if asset.endswith(".zip"):
            names = [n.replace("\\", "/") for n in zipfile.ZipFile(io.BytesIO(data)).namelist()]
            path = program(app, names)
            if not path:
                return app["name"], None, f"cannot tell which program to start in {asset}: {[n for n in names if n.endswith('.exe')]}"
        elif data[:2] != b"MZ":
            return app["name"], None, f"{asset} is not a Windows program"
        return app["name"], dict(name=app["name"], version=version, asset=asset, sha=hashlib.sha256(data).hexdigest(), path=path), asset
    except (subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        return app["name"], None, f"{type(error).__name__}: {str(error)[-160:]}"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as home:
        apps = json.loads(subprocess.check_output([os.path.abspath(sys.argv[1]), "catalog", "--json"], env={"HOME": home, "PATH": os.defpath}))
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(pin, (a for a in apps if not a["guide"])))
    for name, entry, why in rows:
        print(f"{'+' if entry else '-'} {name}: {entry['path'] or '(program)' if entry else ''} {why}", file=sys.stderr)
    OUT.write_text(json.dumps(sorted((e for _, e, _ in rows if e), key=lambda e: e["name"]), indent=1) + "\n")
