"""Build the Bloodex website into website/dist. Run ./build.sh first: the catalog and download come from it."""
from collections import Counter, defaultdict
from html import escape as esc
from pathlib import Path
import base64
import datetime
import hashlib
import json
import os
import re
import shutil
import posixpath
import subprocess
import sys
import tempfile

site = Path(__file__).resolve().parent
root = site.parent
assets = root / "assets"
binary = root / "target/release/bloodex"
out = site / "dist"
shutil.rmtree(out, ignore_errors=True)
for folder in ("apps", "alternatives", "icons", "previews"):
    (out / folder).mkdir(parents=True)
for name in ("style.css", "app.js", "cells.js", "cells.jpg", "desktop.jpg", "still.jpg"):
    shutil.copy(site / name, out)
for name in ("fonts", "thumbs"):
    shutil.copytree(site / name, out / name)
shutil.copy(assets / "icon.svg", out)
shutil.copy(root / ".github/images/banner.jpg", out)
shutil.copy(assets / "icons/NOTICES.txt", out / "icons")
shutil.copy(assets / "previews/sources.txt", out / "previews")
# A system gets a download button once its build exists next to the Linux one.
builds = {"Linux": ("bloodex", "x86-64"), "Windows": ("bloodex-setup.exe", "Windows 10 or later, x86-64"), "macOS": ("bloodex-macos", "Apple silicon")}
builds = {system: (name, needs, (binary.parent / name).is_file()) for system, (name, needs) in builds.items()}
unreleased = bool(os.environ.get("UNRELEASED"))  # no release to link to yet, so nothing on the site offers a download
digest = hashlib.sha256(binary.read_bytes()).hexdigest()

on_windows = {b["name"] for b in json.loads((assets / "windows.json").read_text())} if builds["Windows"][2] else set()

# An empty home keeps personal data on this computer out of the build.
# The app reads submitted projects from the catalog it last downloaded, so it gets today's here.
with tempfile.TemporaryDirectory() as home:
    saved = Path(home, ".local/share/bloodex/catalog.json")
    saved.parent.mkdir(parents=True)
    saved.write_bytes(subprocess.check_output([sys.executable, root / "registry/catalog.py"]))
    apps, drawn = (json.loads(subprocess.check_output([binary, "catalog", what], env={"HOME": home, "PATH": os.defpath})) for what in ("--json", "--icons"))
missing = {p.stem for p in (root / "registry/apps").iterdir()} - {a["name"] for a in apps}
if missing:
    sys.exit(f"Bloodex did not accept the submitted projects, so {sorted(missing)} would be left out")
drawn = {d["name"]: d["svg"].strip() for d in drawn}
github = {r["repo"].lower(): r for r in json.loads((assets / "github.json").read_text())}
platforms = json.loads((site / "platforms.json").read_text())
details = {d["name"]: d for d in json.loads((assets / "details.json").read_text())}

REGISTRY = "https://github.com/Agapenordev/bloodex"
SITE = "https://bloodex.org/"
VERSION = re.search(r'version: "([^"]+)"', (root / "package.blood").read_text())[1]
DOWNLOAD = f"{REGISTRY}/releases/download/v{VERSION}/"
GUIDE = REGISTRY + "/blob/main/registry/CONTRIBUTING.md"
GROUPS = {"Desktop": "Desktop", "Dev": "Development", "Media": "Media", "Data": "Data", "System": "System", "Files": "Files", "Text": "Text"}
# What you build with has its own sections, so categories and types only count finished programs. ui.blood splits them the same way.
MAKERS = {"Libraries": "Libraries", "Build": "Build tools"}
KINDS = {"Desktop": "Desktop app", "CLI": "Command line", "Library": "Library", "Toolkit": "Toolkit", "Web app": "Web app", "Source": "Build from source"}
# How programs spell their own names, and which names mean the same program.
SPELL = {"discord": "Discord", "chromium": "Chromium", "google-chrome": "Chromium", "typora": "Typora", "ghostwriter": "ghostwriter", "firefox": "Firefox",
         "waterfox": "Waterfox", "libreoffice": "LibreOffice", "soffice": "LibreOffice", "postman": "Postman", "bruno": "Bruno", "aseprite": "Aseprite",
         "mkdocs": "MkDocs", "nautilus": "Nautilus", "dolphin": "Dolphin", "nemo": "Nemo", "rg": "ripgrep", "pip3": "pip", "python": "Python",
         "python3": "Python", "claude": "Claude Code", "codex": "Codex", "node": "Node.js", "bun": "Bun", "eslint": "ESLint", "duckdb": "DuckDB",
         "remotion": "Remotion", "typescript": "TypeScript", "tsc": "TypeScript", "imagemagick": "ImageMagick", "playwright": "Playwright",
         "lighthouse": "Lighthouse", "firecrawl": "Firecrawl", "dependabot": "Dependabot", "ffmpeg": "FFmpeg", "clippy": "Clippy"}
TASKS = {s.lower() for s in """shell aliases;transpilers;SQL lineage tools;firewalls;agent hooks;MCP servers;automation;code search;compiler upgrades;hprof tools;
log analyzers;readability;code index;safetensors tools;proxies;model scanners;launcher;container tools;web frameworks;mail clients;email;Blender scripting;3D tools;
3D editors;video editors;terminal UI;native UI components;UI kits;native UI frameworks;desktop;design systems;UI components;system monitors;learning Blood;tutorials;
RSA libraries;Metal bindings;audio codecs;video codecs;ACP SDKs;messaging SDKs;developer toolkits;LLVM backends;contract checkers;agent loops;review scripts;
Blender bridges;terminal assistants;agent workbenches;chiptune players;interactive simulators;character rigging tools;docker build""".replace("\n", "").split(";")}


def spelled(name):
    return SPELL.get(name.strip(), name.strip())


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


replaces = defaultdict(list)
tasks = defaultdict(list)
for a in apps:
    key = a["name"]
    info = details.get(key) or dict(about=a["summary"], features=a["features"])  # submitted since the last release
    repo = github.get((a["repo"] or "anomalyco/blood").lower(), {})
    a.update(about=info["about"], does=info["features"], gh=repo, shared=not a["repo"], stars=repo.get("stars") if a["repo"] else None)
    a["source"] = "https://github.com/" + (a["repo"] or "anomalyco/blood/tree/dev/apps/" + ("bawk2" if key == "bawk" else key))
    a["maker"] = a["repo"].split("/")[0] or "Anomaly"
    a["swap"] = spelled(a["instead"]) if a["instead"] else ""
    a["direct"] = not a["guide"]
    a["systems"] = platforms.get((a["repo"] or key).lower(), ["Linux"] if a["direct"] else [])
    a["icon"] = a["shot"] = a["thumb"] = ""
    for path in [root / "registry/icons" / (key + ".png"), *(assets / "icons" / f / (key + e) for f in ("rendered", "") for e in (".png", ".svg"))]:
        if path.is_file():
            a["icon"] = "icons/" + path.name
            shutil.copyfile(path, out / a["icon"])
            break
    a["own"] = bool(a["icon"])
    if not a["own"]:
        a["icon"] = f"icons/{key}.svg"
        (out / a["icon"]).write_text(drawn[key])
    for path in (folder / (key + e) for folder in (root / "registry/screenshots", assets / "previews") for e in (".jpg", ".png")):
        if path.is_file():
            a["shot"] = "previews/" + path.name
            shutil.copyfile(path, out / a["shot"])
    if (site / "thumbs" / (key + ".jpg")).is_file():
        a["thumb"] = f"thumbs/{key}.jpg"
    for name in dict.fromkeys(spelled(n) for n in a["alternative"].split("•") if n.strip() and n.strip() != "fireblood"):  # Octopus used to be called Fireblood
        (tasks if name.lower() in TASKS else replaces)[name].append(a)
by = {a["name"]: a for a in apps}
rank = lambda a: (-(a["stars"] or 0), a["title"].lower())
for name, found in replaces.items():
    found.sort(key=lambda a: (a["swap"] != name, *rank(a)))
systems = Counter(s for a in apps for s in a["systems"])
direct = sum(a["direct"] for a in apps)
libraries = [a for a in apps if a["kind"] in ("Library", "Toolkit")]
for a in libraries:
    a["shelf"] = "Libraries" if a["kind"] == "Library" or a["name"] in ("blood-web", "blood-native", "oxy") else "Build"
programs = [a for a in apps if a not in libraries]

ICONS = {"search": '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>', "arrow": '<path d="M5 12h14m-5.5-5.5L19 12l-5.500 5.500"/>',
         "down": '<path d="M12 4v11m-4.500-4.500L12 15l4.500-4.500M5 19.500h14"/>', "chevron": '<path d="m7 10 5 5 5-5"/>', "menu": '<path d="M4 8h16M4 16h16"/>',
         "close": '<path d="m6 6 12 12M18 6 6 18"/>', "check": '<path d="m5 12.500 4.500 4.500L19 7.500"/>', "out": '<path d="M8 16 16.500 7.500M9 7h8v8"/>',
         "star": '<path fill="currentColor" stroke="none" d="m12 3.500 2.600 5.400 5.900.8-4.300 4.100 1.100 5.900-5.300-2.900-5.300 2.900 1.100-5.900L3.500 9.700l5.900-.8z"/>',
         "github": '<path fill="currentColor" stroke="none" transform="translate(2 2) scale(1.25)" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/>'}


def svg(name):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


TICK = svg("check")


def icon(a, up=""):
    return f'<img class="icon" src="{up}{a["icon"]}" alt="" loading="lazy">'


def stars(a):
    return f'<span class="stars">{svg("star")}{a["stars"]:,}</span>' if a["stars"] else ""


def versus(a):
    return f'Alternative to <b>{esc(a["swap"])}</b>' if a["swap"] else KINDS[a["kind"]]


def name_row(a, up=""):
    return f'<div class="who">{icon(a, up)}<div><h3>{esc(a["title"])}</h3><p>{versus(a)}</p></div></div>'


def card(a, up="", data=""):
    return f'''<a class="card" href="{up}apps/{a["name"]}.html"{data}>{name_row(a, up)}
<p class="sum">{esc(a["summary"])}</p><div class="meta"><span>{KINDS[a["kind"]]}</span>{stars(a)}</div></a>'''


def picture(a, up="", big=False):
    image = a["shot"] if big else a["thumb"]
    return f'''<a class="pic" href="{up}apps/{a["name"]}.html"><div class="frame"><img src="{up}{image}" alt="{esc(a["title"])} screenshot" loading="lazy"></div>
{name_row(a, up)}</a>'''


def either(words):
    return " and ".join(filter(None, (", ".join(words[:-1]), words[-1])))


def field(up, hint, size=""):
    return f'''<form class="search {size}" action="{up}apps.html" role="search">{svg("search")}<input type="search" name="q" placeholder="{hint}" aria-label="{hint}"
autocomplete="off" spellcheck="false"><div class="found" hidden></div></form>'''


def code(text, label="Copy"):
    return f'<div class="code"><pre>{esc(text)}</pre><button class="copy" type="button">{label}</button></div>'


def go(text, href):
    return f'<a class="go" href="{href}">{text}{svg("arrow")}</a>'


NAV = (("apps.html", "Apps"), ("alternatives.html", "Alternatives"), ("developers.html", "For developers"), ("submit.html", "Submit"), ("about.html", "About"))
groups = Counter(a["group"] for a in programs)
makers = Counter(a["shelf"] for a in libraries)
TYPES = {k: v for k, v in KINDS.items() if k not in ("Library", "Toolkit")}
kinds = Counter(a["kind"] for a in apps)


def clean(html, path):
    """Point internal links at addresses without .html, which GitHub Pages serves from the same files."""
    def link(m):
        target = posixpath.normpath(posixpath.join("/", posixpath.dirname(path), m[2]))
        return f'{m[1]}="{"/" if target == "/index" else target}{m[3]}"'
    return re.sub(r'\b(href|action)="([\w./-]+)\.html([?#][^"]*)?"', lambda m: link(re.match(r'(\w+)="(.+?)\.html(.*)"$', m[0])), html)


def page(path, title, description, body, section="", scripts="", kind=""):
    up = "/" if path == "404.html" else "../" * path.count("/")  # the error page is served at any depth
    address = SITE + ("" if path == "index.html" else path.removesuffix(".html"))
    links = ""
    for href, text in NAV:
        here = ' aria-current="page"' if href == section else ""
        if href == "apps.html":
            menu = "".join(f'<a href="{up}apps.html?group={k}">{v}<span>{groups[k]}</span></a>' for k, v in GROUPS.items())
            types = "".join(f'<a href="{up}apps.html?kind={k}">{t}<span>{kinds[k]}</span></a>' for k, t in TYPES.items())
            shelf = "".join(f'<a href="{up}apps.html?group={k}">{t}<span>{makers[k]}</span></a>' for k, t in MAKERS.items())
            links += f'''<div class="drop"><a href="{up}{href}"{here}>{text}{svg("chevron")}</a><div class="menu"><div><h2>Category</h2>{menu}</div><div><h2>Type</h2>{types}<h2>Blood it</h2>{shelf}</div></div></div>'''
        else:
            links += f'<a href="{up}{href}"{here}>{text}</a>'
    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}"><meta name="theme-color" content="#0b0909"><meta name="color-scheme" content="dark">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:image" content="{SITE}banner.jpg"><meta name="twitter:card" content="summary_large_image"><link rel="canonical" href="{address}">
<link rel="icon" href="{up}icon.svg"><link rel="preload" href="{up}fonts/funnel-display.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}style.css"><script defer src="{up}index.js"></script>{scripts}<script defer blocking="render" src="{up}app.js"></script></head>
<body class="{kind}" data-up="{up}"><a class="skip" href="#main">Skip to content</a>
<header class="nav"><div class="wrap"><a class="logo" href="{up}index.html"><img src="{up}icon.svg" width="22" height="25" alt="">Bloodex</a>
<nav id="links" aria-label="Main">{links}<a class="only-menu" href="{REGISTRY}">GitHub</a></nav><div class="tools"><button class="round find" type="button" aria-label="Search">{svg("search")}</button>
<a class="repo" href="{REGISTRY}" aria-label="Star Bloodex on GitHub">{svg("github")}<span>{svg("star")}</span></a>
<a class="button small" href="{up}get.html">Get Bloodex</a><button class="round more" type="button" aria-label="Menu" aria-expanded="false" aria-controls="links">{svg("menu")}</button></div></div></header>
<main id="main">{body}</main>
<footer><div class="wrap"><div class="end"><a class="logo" href="{up}index.html"><img src="{up}icon.svg" width="22" height="25" alt="">Bloodex</a><p>The index of apps written in Blood. Independent and community-built.</p></div>
<div><h2>Browse</h2><a href="{up}apps.html">All apps</a><a href="{up}apps.html?kind=Desktop">Desktop apps</a><a href="{up}apps.html?kind=CLI">Command line</a><a href="{up}alternatives.html">Alternatives</a></div>
<div><h2>Build</h2><a href="{up}developers.html">Libraries and toolkits</a><a href="{up}submit.html">Submit a project</a><a href="https://github.com/anomalyco/blood">The Blood language</a></div>
<div><h2>Bloodex</h2><a href="{up}get.html">Desktop app</a><a href="{up}about.html">About</a><a href="{up}about.html#credits">Credits</a><a href="{REGISTRY}">Source on GitHub</a></div></div></footer>
<dialog class="finder" aria-label="Search">{field(up, "Search apps or a program you use")}</dialog></body></html>'''
    (out / path).write_text(clean(html, path))


# ---- Home
swaps = [by[n] for n in ("bludcord", "blood-office", "blodo", "hemoglobin", "switchblade", "transfuse", "bloodetcher")]
commands = [by[n] for n in ("bgrep", "bdu", "bfd", "bjq", "bdiff") if by[n]["output"]]
rows = "".join(f'''<a href="apps/{a["name"]}.html"{' class="on"' if i == 0 else ""}><span>{esc(a["swap"])}</span><small>{icon(a)}{esc(a["title"])}{svg("arrow")}</small></a>''' for i, a in enumerate(swaps))
stage = "".join(f'<img src="{a["shot"]}" alt="{esc(a["title"])} screenshot"{" class=on" if i == 0 else " loading=lazy"}>' for i, a in enumerate(swaps))
tabs = "".join(f'<button type="button" role="tab" id="t{i}" aria-controls="s{i}" aria-selected="{str(i == 0).lower()}"{"" if i == 0 else " tabindex=-1"}><b>{esc(a["title"])}</b><span>Alternative to {esc(a["swap"])}</span></button>' for i, a in enumerate(commands))
screens = "".join(f'''<div role="tabpanel" id="s{i}" aria-labelledby="t{i}"{"" if i == 0 else " hidden"}><pre><i>$</i> <span class="typed">{esc(a["example"])}</span>
<output>{esc(chr(10).join(a["output"].splitlines()[:11]))}</output></pre><p>{esc(a["summary"])}<a class="go" href="apps/{a["name"]}.html">Details{svg("arrow")}</a></p></div>''' for i, a in enumerate(commands))
aisles = ""
for key, label in GROUPS.items():
    some = sorted((a for a in programs if a["group"] == key and a["own"]), key=rank)[:4]
    aisles += f'<a href="apps.html?group={key}"><h3>{label}</h3><p>{esc(", ".join(a["title"] for a in some))}</p><div class="stack">{"".join(icon(a) for a in some)}</div><span>{groups[key]}</span></a>'
blocks = [by[n] for n in ("oxy", "serumui", "batatui", "blood-web", "duniya", "heme")]
page("index.html", "Bloodex: the index of apps written in Blood", f"Find, compare and install {len(apps)} desktop apps, command-line tools and libraries written in Blood.", f'''
<section class="hero"><div class="stream"><img src="still.jpg" alt=""><canvas aria-hidden="true"></canvas><div class="tag" aria-hidden="true"><b></b><span></span></div></div>
<div class="wrap"><h1>The index of apps written in Blood</h1><p class="lead">{len(apps)} apps, tools and libraries. Search for a program you already use and see what can take its place.</p>
{field("", "Try Discord, grep or LibreOffice", "large")}<div class="links">{go("Browse all apps", "apps.html")}{go("Get the desktop app", "get.html")}</div></div></section>
<section class="wrap swap"><h2>What do you use today?</h2><p class="lead">Pick a program to see its counterpart.</p><div class="split"><div class="list">{rows}</div><div class="stage">{stage}</div></div>
{go(f"All {len(replaces)} programs", "alternatives.html")}</section>
<section class="wrap"><div class="top"><h2>Made for the desktop</h2>{go("See all desktop apps", "apps.html?kind=Desktop")}</div>
<div class="mosaic">{picture(by["bloodshot"], big=True)}{picture(by["fullbleed"])}{picture(by["bloodlust"])}{picture(by["blood-form"])}{picture(by["bloodsnap"])}{picture(by["blooddisk"])}</div></section>
<section class="wrap shell"><div><h2>Familiar commands, new insides</h2><p class="lead">{kinds["CLI"]} command-line tools, many modelled on ones you know. This is sample output from the catalog.</p><div role="tablist" aria-label="Command-line tools">{tabs}</div></div>
<div class="term">{screens}</div></section>
<section class="wrap"><h2>Browse by category</h2><div class="aisles">{aisles}</div></section>
<section class="band"><div class="wrap"><div><h2>Install from your desktop</h2><p>Bloodex is also an app, written in Blood. It checks every download against its published checksum, keeps your tools in one place and removes them cleanly.</p>
<div class="links"><a class="button light" href="get.html">Get Bloodex</a></div></div><img src="desktop.jpg" width="1440" height="900" alt="Bloodex on the desktop, showing Bloodshot" loading="lazy"></div></section>
<section class="wrap"><div class="top"><h2>Building something in Blood?</h2>{go(f"All {len(libraries)} libraries and toolkits", "developers.html")}</div><div class="grid">{"".join(card(a) for a in blocks)}</div>
<div class="invite"><div><h3>Add your project to the catalog</h3><p>One small file, one pull request, reviewed by a person.</p></div><a class="button quiet" href="submit.html">How to submit</a></div></section>''',
     kind="home", scripts='<script defer src="cells-data.js"></script><script defer src="cells.js"></script>')
carried = [by[n] for n in "bludcord blodo blood-office hemoglobin switchblade bloodshot transfuse fullbleed bloodlust baku crypt oxy serumui platelet pdfblood bloodborne".split()]
atlas = base64.b64encode((site / "cells.jpg").read_bytes()).decode()  # inlined so WebGL can read it from file:// too
(out / "cells-data.js").write_text(f'const CELLS={json.dumps([[a["name"], a["title"], "Alternative to " + a["swap"]] for a in carried])};const ATLAS="data:image/jpeg;base64,{atlas}";')
(out / "cells.jpg").unlink()

# ---- Catalog
cards = ""
for a in sorted(apps, key=rank):
    date = a["gh"].get("created", "") if a["repo"] else ""
    cards += card(a, data=f' data-name="{a["name"]}" data-kind="{a["kind"]}" data-group="{a.get("shelf", a["group"])}" data-direct="{int(a["direct"])}" data-systems="{" ".join(a["systems"])}" data-stars="{a["stars"] or 0}" data-date="{date}"')


def choice(name, options, counts):
    return "".join(f'<label><input type="radio" name="{name}" value="{k}">{v}<span>{counts[k]}</span></label>' for k, v in options.items())


def pick(name, label, options):
    rows = "".join(f'<option value="{k}">{v}</option>' for k, v in options.items())
    return f'<label class="sort">{svg("chevron")}<select name="{name}" form="filters" aria-label="{label}"><option value="">Any {label.lower()}</option>{rows}</select></label>'


page("apps.html", "All apps · Bloodex", f"Search and filter {len(apps)} projects written in Blood.", f'''<section class="wrap catalog"><form class="filters" id="filters" aria-label="Filters">
<fieldset><legend>Categories</legend><label><input type="radio" name="group" value="" checked>All<span>{len(programs)}</span></label>{choice("group", GROUPS, groups)}</fieldset>
<fieldset><legend>Blood it</legend>{choice("group", MAKERS, makers)}</fieldset>
<label class="check"><input type="checkbox" name="direct" value="1">One-click install<span>{sum(a["direct"] for a in programs)}</span></label></form>
<div><div class="head"><h1>All apps</h1><p class="count" role="status">{len(programs)} projects</p></div><div class="bar"><label class="search">{svg("search")}<input type="search" id="q" placeholder="Name, task or a program you use" aria-label="Filter apps" autocomplete="off" spellcheck="false"></label>
{pick("kind", "Type", TYPES)}{pick("system", "System", {s: s for s in builds})}<label class="sort"><span>Sort</span>{svg("chevron")}<select id="sort"><option value="stars">Most stars</option><option value="name">Name</option><option value="date">Newest</option></select></label></div>
<div class="grid" id="cards">{cards}</div><div class="none" hidden><h2>Nothing matches that</h2><p>Try fewer words, or clear the filters.</p><button class="button quiet" type="button">Clear filters</button></div></div></section>''', "apps.html")


# ---- One page per project
def day(text):
    return datetime.date.fromisoformat(text).strftime("%-d %b %Y") if text else ""


def related(a):
    mine = set(a["alternative"].lower().split(" • "))
    near = [(3 * len(mine & set(b["alternative"].lower().split(" • "))) + (b["group"] == a["group"]) + (b["kind"] == a["kind"]), b) for b in apps if b is not a]
    return [b for s, b in sorted(near, key=lambda x: (-x[0], *rank(x[1]))) if s][:3]


def releases(a):
    return f"https://github.com/{a['repo']}/releases" if a["repo"] else a["source"]


for a in apps:
    gh, title = a["gh"], esc(a["title"])
    guide = a["guide"]
    others = [s for s in a["systems"] if s != "Linux" and not (s == "Windows" and a["name"] in on_windows)]
    elsewhere = f'<p>{either(others)} builds are on the project’s <a href="{releases(a)}">release page</a></p>' if others else ""
    if a["direct"]:
        act = f'''<div class="install"><h2>Install with Bloodex</h2>{code("bloodex install " + a["name"])}<p>New here? <a href="../get.html">Get Bloodex first</a></p>{"<p>Works on Linux and Windows</p>" if a["name"] in on_windows else ""}{elsewhere}</div>'''
    else:
        act = f'''<div class="install"><h2>{"Open in your browser" if a["kind"] == "Web app" else "Set up from the project"}</h2><p>{"This one runs on the web, so there is nothing to install." if a["kind"] == "Web app" else "The maintainer publishes the steps. Bloodex does not package this one."}</p><a class="button" href="{esc(guide)}">{"Open " + title if a["kind"] == "Web app" else "Read the guide"}{svg("out")}</a></div>'''
    facts = [("Developer", a["maker"]), ("Category", MAKERS.get(a.get("shelf"), GROUPS[a["group"]])), ("Type", KINDS[a["kind"]]), ("Version", a["version"]),
             ("Downloads for", ", ".join(a["systems"])), ("Released", "" if a["shared"] else day(gh.get("published", ""))), ("License", gh.get("license") or ""),
             ("Blood repo stars" if a["shared"] else "Stars", f'{gh["stars"]:,}' if gh.get("stars") else ""), ("Forks", "" if a["shared"] or not gh.get("forks") else f'{gh["forks"]:,}'),
             ("Open issues", "" if a["shared"] else str(gh.get("issues", ""))), ("Started", "" if a["shared"] else day(gh.get("created", ""))), ("Last update", "" if a["shared"] else day(gh.get("pushed", "")))]
    facts = "".join(f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in facts if v)
    if a["sha"]:
        facts += f'<div class="sum256"><dt>SHA-256</dt><dd><code>{a["sha"]}</code></dd></div>'
    places = f'<a href="{esc(a["source"])}">Source code{svg("out")}</a>' + (f'<a href="{esc(gh["site"])}">Website{svg("out")}</a>' if gh.get("site", "").startswith("https://") and not a["shared"] else "")
    main = ""
    if a["shot"]:
        main += f'<button class="view" type="button" aria-label="Enlarge screenshot"><img src="../{a["shot"]}" alt="{title} screenshot"></button>'
    main += f'<section><h2>About {title}</h2><p>{esc(a["about"])}</p></section>'
    main += f'<section><h2>What it does</h2><ul class="does">{"".join(f"<li>{TICK}{esc(f)}</li>" for f in a["does"])}</ul></section>'
    if a["note"]:
        main += f'<section class="note"><h2>Before you start</h2><p>{esc(a["note"])}</p></section>'
    if a["example"]:
        sample = f'\n<output>{esc(a["output"])}</output>' if a["output"] else ""
        main += f'<section><h2>Try it</h2><div class="term"><pre><i>$</i> {esc(a["example"])}{sample}</pre></div></section>'
    if a["swap"]:
        text = (f"{title} is meant to feel familiar. Check the notes above before you swap it into a script." if a["familiar"]
                else f"{title} covers similar ground, but it is a separate project. Files, settings and shortcuts may not carry over.")
        target = f"../alternatives/{slug(a['swap'])}.html" if a["swap"] in replaces else "../alternatives.html#tasks"
        main += f'<section><h2>If you use {esc(a["swap"])}</h2><p>{text}</p>{go("See alternatives to " + esc(a["swap"]), target)}</section>'
    page(f"apps/{a['name']}.html", f"{a['title']} · Bloodex", a["summary"], f'''<article class="wrap app"><nav class="crumbs" aria-label="Breadcrumb"><a href="../apps.html">Apps</a><a href="../apps.html?group={a.get("shelf", a["group"])}">{MAKERS.get(a.get("shelf"), GROUPS[a["group"]])}</a><span>{title}</span></nav>
<header>{icon(a, "../")}<div><h1>{title}</h1><p class="lead">{esc(a["summary"])}</p><p class="line"><span>{versus(a)}</span>{stars(a)}</p></div>{act}</header>
<div class="body"><div class="main">{main}</div><aside><h2>Details</h2><dl>{facts}</dl><div class="places">{places}</div></aside></div>
<section class="like"><h2>More like this</h2><div class="grid">{"".join(card(b, "../") for b in related(a))}</div></section></article>''', "apps.html")

# ---- Alternatives
home_of = defaultdict(list)
for name, found in replaces.items():
    home_of[found[0]["group"]].append(name)


def pair(name, found, href):
    a = found[0]
    more = f" and {len(found) - 1} more" if len(found) > 1 else ""
    return f'<a href="{href}" data-find="{esc((name + " " + " ".join(f["title"] for f in found)).lower())}">{icon(a)}<b>{esc(name)}</b><span>{esc(a["title"])}{more}</span></a>'


listing = "".join(f'<section><h2>{GROUPS[g]}</h2><div class="pairs">{"".join(pair(n, replaces[n], f"alternatives/{slug(n)}.html") for n in sorted(home_of[g], key=str.lower))}</div></section>' for g in GROUPS)
listing += f'<section id="tasks"><h2>By task</h2><div class="pairs">{"".join(pair(n[0].upper() + n[1:], f, f"apps/{f[0]["name"]}.html") for n, f in sorted(tasks.items(), key=lambda x: x[0].lower()))}</div></section>'
page("alternatives.html", "Alternatives · Bloodex", f"Look up {len(replaces)} programs and find a counterpart written in Blood.", f'''<section class="wrap opening"><h1>Find a counterpart for what you use</h1><p class="lead">{len(replaces)} programs matched with projects written in Blood. Some are close replacements and others cover part of the job, so check the notes before you switch.</p>
<label class="search large">{svg("search")}<input type="search" id="programs" placeholder="Filter programs" aria-label="Filter programs" autocomplete="off" spellcheck="false"></label></section>
<div class="wrap listing">{listing}<div class="none" hidden><h2>No match for that program yet</h2><p>If you know a Blood project that fits, you can add it.</p><a class="button quiet" href="submit.html">Submit a project</a></div></div>''', "alternatives.html")
for name, found in replaces.items():
    body = ""
    for a in found:
        shot = f'<a class="frame" href="../apps/{a["name"]}.html"><img src="../{a["shot"]}" alt="{esc(a["title"])} screenshot"></a>' if a["shot"] else ""
        note = f'<h3>Before you start</h3><p>{esc(a["note"].replace("the demo below", "the demo"))}</p>' if a["note"] else ""
        body += f'''<section class="match{" wide" if shot else ""}"><div>{name_row(a, "../")}<p>{esc(a["about"])}</p><ul class="does">{"".join(f"<li>{svg('check')}{esc(f)}</li>" for f in a["does"])}</ul>{note}
<div class="links"><a class="button" href="../apps/{a["name"]}.html">See {esc(a["title"])}</a><span class="meta">{KINDS[a["kind"]]}{stars(a)}</span></div></div>{shot}</section>'''
    others = [n for n in sorted(home_of[found[0]["group"]], key=str.lower) if n != name]
    at = sum(map(ord, name)) % max(1, len(others))
    others = (others[at:] + others[:at])[:6]
    page(f"alternatives/{slug(name)}.html", f"{name} alternatives written in Blood · Bloodex", f"Projects written in Blood that do a similar job to {name}.", f'''<article class="wrap versus"><nav class="crumbs" aria-label="Breadcrumb"><a href="../alternatives.html">Alternatives</a><span>{esc(name)}</span></nav>
<h1>{esc(name)} {"alternatives" if len(found) > 1 else "alternative"} written in Blood</h1>{body}<section><h2>Other programs</h2><div class="pairs">{"".join(pair(n, replaces[n], slug(n) + ".html").replace('src="icons', 'src="../icons') for n in others)}</div></section></article>''', "alternatives.html")

# ---- Developers
SHELVES = (("Interfaces", "Windows, components and terminal screens", "oxy serumui ichor blood-native batatui blood-btop"),
           ("Web and servers", "Frameworks, sign-in and server pieces", "blood-web hemorva redd bite blood-oath bloody-auth"),
           ("Graphics, sound and games", "Images, codecs, maps and engines", "duniya heme angiogram korotkoff ferritin mapblood baku bloodblender bloodyframes"),
           ("Math and data", "Arrays, linear algebra and models", "hematite blood-lapack bloodspark bchess"),
           ("Agents and messaging", "Clients, protocols and loops", "blood-acp discord.blood bloodchat-core wikibot.blood sweat tears"))
placed = {n for s in SHELVES for n in s[2].split()}
shelves = [(t, d, [by[n] for n in names.split()]) for t, d, names in SHELVES]
shelves.append(("Tools for the trade", "Packaging, bindings and learning", [a for a in libraries if a["name"] not in placed]))
jump = "".join(f'<a href="#{slug(t)}">{t}<span>{len(l)}</span></a>' for t, _, l in shelves)
page("developers.html", "For developers · Bloodex", f"{len(libraries)} libraries and toolkits for building with Blood.", f'''<section class="wrap opening"><h1>Parts for your next Blood project</h1><p class="lead">{len(libraries)} libraries and toolkits, each linked to its source and setup guide.</p><nav class="jump" aria-label="Sections">{jump}</nav></section>
{"".join(f'<section class="wrap" id="{slug(t)}"><h2>{t}</h2><p class="lead">{d}</p><div class="grid">{"".join(card(a) for a in sorted(l, key=rank))}</div></section>' for t, d, l in shelves)}
<section class="wrap"><div class="invite"><div><h3>Wrote a library of your own?</h3><p>Add it so other people can find it.</p></div><a class="button quiet" href="submit.html">How to submit</a></div></section>''', "developers.html")

# ---- Get Bloodex
setup = "" if unreleased else f'''<section class="wrap steps"><h2>Set it up on Linux</h2><ol><li><h3>Make it runnable</h3><p>Move the file somewhere on your PATH and mark it as a program.</p>{code("mkdir -p ~/.local/bin" + chr(10) + "install -m 755 ~/Downloads/bloodex ~/.local/bin/bloodex")}</li>
<li><h3>Check the download</h3><p>The result should match this checksum.</p>{code("echo '" + digest + "  '$HOME/.local/bin/bloodex | sha256sum -c")}</li><li><h3>Open it</h3><p>Run it with no arguments for the window, or with a command in the terminal.</p>{code("bloodex")}</li></ol></section>'''
if builds["Windows"][2] and not unreleased:
    setup += f'''<section class="wrap steps"><h2>Set it up on Windows</h2><ol><li><h3>Open the installer</h3><p>It installs for your account only, so it needs no administrator.</p></li>
<li><h3>Get past the warning</h3><p>The installer isn’t signed yet, so Windows may say it protected your PC. Choose More info, then Run anyway.</p></li><li><h3>Open it</h3><p>Bloodex is in the Start menu. {len(on_windows)} projects install on Windows so far, and the others link to their own page.</p></li></ol></section>'''
tiles = "".join(f'''<div><h3>{system}</h3><p>{("Next version coming soon" if unreleased else needs) if ready else "Coming soon"}</p>{f'<a class="button light" href="{DOWNLOAD}{name}">{svg("down")}Download</a><small>{(binary.parent / name).stat().st_size / 1e6:.0f} MB</small>' if ready and not unreleased else ""}</div>''' for system, (name, needs, ready) in builds.items())
page("get.html", "Get Bloodex", "Download the Bloodex desktop app and command-line tool.", f'''<section class="band tall"><div class="wrap"><div><h1>Bloodex on your desktop</h1><p>Browse the catalog, install with one click and keep track of what you have. The window and the command line are the same file.</p><div class="systems">{tiles}</div></div><img src="desktop.jpg" width="1440" height="900" alt="Bloodex on the desktop, showing Bloodshot"></div></section>
{setup}
<section class="wrap split even"><div><h2>In the terminal</h2><p class="lead">Everything the window does for installing works from a shell too.</p></div><dl class="cmds">{"".join(f"<div><dt><code>{c}</code></dt><dd>{d}</dd></div>" for c, d in (("bloodex search notes", "Search the catalog"), ("bloodex suggest", "Match programs on your PATH"), ("bloodex info bgrep", "Read about a project"), ("bloodex install bgrep", "Download, verify and install"), ("bloodex list", "See what is installed"), ("bloodex remove bgrep", "Take it off again")))}</dl></section>
<section class="wrap"><h2>How it treats your computer</h2><div class="plain"><div><h3>No root needed</h3><p>Apps go in your home folder, never in system folders. Commands you already have are left alone.</p></div><div><h3>Verified downloads</h3><p>Each release is pinned. If the SHA-256 does not match, nothing is installed.</p></div><div><h3>No setup scripts</h3><p>Bloodex never runs scripts from inside an archive.</p></div><div><h3>Works offline</h3><p>The catalog ships inside the app. Only installing and refreshing need a connection.</p></div></div>
<p class="fine">On Linux, Bloodex uses your graphics driver (Vulkan) and curl, which most desktops already have.</p></section>''', kind="get")

# ---- Submit
sample = '''{
  "name": "my-player",
  "title": "My Player",
  "repo": "owner/my-player",
  "kind": "Desktop",
  "group": "Media",
  "alternative": "VLC • mpv",
  "instead": "VLC",
  "summary": "Play local videos with keyboard controls.",
  "features": ["Load subtitles from a file."],
  "note": "Requires Vulkan and a Wayland display.",
  "version": "1.0.0",
  "asset": "my-player-linux-x64.tar.gz",
  "folder": "bin/",
  "sha": "<sha256sum of the release file>",
  "example": "my-player movie.mp4"
}'''
page("submit.html", "Submit a project · Bloodex", "Add a project written in Blood to the Bloodex catalog.", f'''<section class="wrap opening"><h1>Add your project</h1><p class="lead">If it is written in Blood and the source is public, it can be listed. You write one small file, add an icon and a screenshot if you have them, and a maintainer reviews it.</p><div class="links"><a class="button" href="{GUIDE}">Open the full guide{svg("out")}</a></div>
</section>
<section class="wrap steps"><h2>Three steps</h2><ol><li><h3>Describe the project</h3><p>Create registry/apps/my-player.json. For a library or something people build themselves, leave out the download fields and set “guide” to your setup page.</p>{code(sample)}</li>
<li><h3>Add its pictures</h3><p>Both are optional. The icon is a square PNG in registry/icons/my-player.png, 128 to 512 pixels wide and up to 100 KB. The screenshot is a PNG or JPEG in registry/screenshots/my-player.png, 640 to 2560 pixels wide and up to 1 MB. It appears on the project’s page here and in the app.</p></li>
<li><h3>Open a pull request</h3><p>Target the main branch. Link your README, the Blood source and any release, and say what you tested.</p>{code("python3 registry/catalog.py > /dev/null")}</li></ol></section>
<section class="wrap"><h2>What reviewers look at</h2><div class="plain"><div><h3>The claims</h3><p>The summary and features should match what the project does today.</p></div><div><h3>The package</h3><p>For direct installs, a Linux x86-64 program, AppImage or tar.gz for now. Up to 64 MiB for desktop archives, 32 MiB for the rest.</p></div><div><h3>The requirements</h3><p>Accounts, hardware and runtimes people need belong in the note.</p></div><div><h3>The source</h3><p>Public, so anyone can read what they are about to run.</p></div></div></section>''', "submit.html")

# ---- About
waiting = [s for s, b in builds.items() if not b[2]]
coming = f", and {either(waiting)} {'versions are' if len(waiting) > 1 else 'is'} coming" if waiting else ""
faq = (("Why Bloodex?", "Blood plus index. It lists what has been written in the language and points you to it. Earlier builds were called Bloodbank and Marrow."),
       ("What is Blood?", 'A programming language from Anomaly. Its compiler and a family of command-line tools live in <a href="https://github.com/anomalyco/blood">one public repository</a>, and many of those tools are listed here.'),
       ("Who makes the apps?", "Their own authors. Bloodex links to each project and names its developer. It does not host the source or change the programs."),
       ("Is a listing a security review?", "No. Maintainers look at the source, the package and its claims before adding a project, and downloads are checked against a pinned checksum. That is not a guarantee, so read the project page and its notes first."),
       ("Why do some apps have no install command?", f"{direct} of {len(apps)} install directly with Bloodex. The rest are libraries, web apps or projects you build yourself, so their pages link to the maintainer’s guide."),
       ("Which systems does it support?", f"Bloodex runs on {either([s for s, b in builds.items() if b[2]])}{coming}. Many of the projects already publish their own builds: {systems['Linux']} for Linux, {systems['Windows']} for Windows and {systems['macOS']} for macOS. Each project page lists them."),
       ("What does Bloodex collect?", "This site has no analytics and sets no cookies. In the desktop app, searches, bookmarks and installed apps stay on your computer."))
page("about.html", "About Bloodex", "What Bloodex is, how projects get listed and who made the artwork.", f'''<section class="wrap opening"><h1>Where Blood software gets found</h1><p class="lead">Blood projects are scattered across personal repositories. Bloodex puts them in one place, says plainly what each one does, and matches them with the programs people already know.</p></section>
<section class="wrap figures"><div><b>{len(apps)}</b><span>projects</span></div><div><b>{len({a["maker"] for a in apps})}</b><span>developers</span></div><div><b>{len(replaces)}</b><span>programs matched</span></div><div><b>{direct}</b><span>direct installs</span></div></section>
<section class="wrap split even"><h2>Questions</h2><div class="faq">{"".join(f"<details{' open' if i == 0 else ''}><summary>{q}{svg('chevron')}</summary><p>{t}</p></details>" for i, (q, t) in enumerate(faq))}</div></section>
<section class="wrap split even" id="credits"><h2>Credits</h2><div class="prose"><p>Screenshots and icons belong to their projects. Sources and licenses are listed in <a href="previews/sources.txt">screenshot sources</a> and <a href="icons/NOTICES.txt">icon notices</a>.</p><p>Set in <a href="fonts/Funnel-OFL.txt">Funnel</a> and <a href="fonts/GeistMono-OFL.txt">Geist Mono</a>, both under the Open Font License. The red cells on the home page are drawn live from the measured outline of a human red blood cell, published by Evans and Fung in 1972.</p><p>Repository figures come from GitHub and were saved when this site was built on {datetime.date.today().strftime("%-d %B %Y")}.</p></div></section>''', "about.html")
page("404.html", "Page not found · Bloodex", "This page does not exist.", f'<section class="wrap opening lost"><h1>That page is not here</h1><p class="lead">It may have moved, or the project was renamed.</p>{field("/", "Search the catalog", "large")}</section>')

(out / "index.js").write_text("const INDEX=" + json.dumps([[a["name"], a["title"], a["swap"], " ".join(spelled(n) + " " + n for n in a["alternative"].split("•")), a["summary"], KINDS[a["kind"]], a["icon"], a["stars"] or 0] for a in apps], ensure_ascii=False, separators=(",", ":")) + ";")
pages = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.html") if p.name != "404.html")
(out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}{'' if p == 'index.html' else p.removesuffix('.html')}</loc></url>" for p in pages) + "</urlset>")
(out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n")
(out / ".nojekyll").touch()
print(f"{len(list(out.rglob('*.html')))} pages, {len(replaces)} programs, {len(tasks)} tasks, {sum(f.stat().st_size for f in out.rglob('*') if f.is_file()) / 1e6:.1f} MB")
