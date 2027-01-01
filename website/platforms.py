"""Refresh website/platforms.json: which systems each project publishes downloads for. Needs a signed-in GitHub CLI."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import subprocess
import urllib.request

site = Path(__file__).resolve().parent
SYSTEMS = (("Linux", r"linux|\.deb$|\.rpm$|\.appimage$|\.flatpak$"), ("Windows", r"windows|(?<!dar)win(32|64|-|_)|\.exe$|\.msi$"), ("macOS", r"darwin|macos|osx|apple|[-_.]mac[-_.]|\.dmg$"))
NOT_PROGRAMS = r"\.(sha256|sha512|sig|asc|minisig|json|txt|md|build|pem|sbom|ps1|sh|blockmap|ya?ml)$"


def systems(names):
    names = [n.lower() for n in names if not re.search(NOT_PROGRAMS, n.lower())]
    return [system for system, pattern in SYSTEMS if any(re.search(pattern, n) for n in names)]


repos = [r["repo"] for r in json.loads((site.parent / "assets/github.json").read_text())]
query = "{" + " ".join('r%d:repository(owner:"%s",name:"%s"){releases(first:3,orderBy:{field:CREATED_AT,direction:DESC}){nodes{releaseAssets(first:100){nodes{name}}}}}' % (i, *r.split("/")) for i, r in enumerate(repos)) + "}"
data = json.loads(subprocess.run(["gh", "api", "graphql", "-F", "query=@-"], input=query, capture_output=True, text=True, check=True).stdout)["data"]
found = {}
for i, repo in enumerate(repos):
    releases = [[a["name"] for a in n["releaseAssets"]["nodes"]] for n in (data[f"r{i}"] or {"releases": {"nodes": []}})["releases"]["nodes"]]
    found[repo.lower()] = systems(next((names for names in releases if names), []))


def anomaly(name):  # tools from the Blood repository publish their own release index
    try:
        with urllib.request.urlopen(f"https://anoma.ly/release/{name}/cli/stable.json", timeout=20) as r:
            return name, systems(json.load(r)["release"]["targets"])
    except OSError:
        return name, []


details = json.loads((site.parent / "assets/details.json").read_text())
listed = set(re.findall(r"https://github.com/anomalyco/blood/tree/dev/apps/([\w-]+)", (site.parent / "catalog.blood").read_text()))
with ThreadPoolExecutor(8) as pool:
    for name, got in pool.map(anomaly, sorted({d["name"] for d in details if re.match(r"b[a-z]+$|blood-tools$", d["name"])} | listed)):
        if got:
            found[name] = got
(site / "platforms.json").write_text(json.dumps(dict(sorted(found.items())), indent=1) + "\n")
