# Development

## Code layout

| File | What's in it |
| --- | --- |
| `main.blood` | Command line entry point |
| `catalog.blood` | The bundled catalog and search |
| `registry.blood` | Downloading and caching new listings |
| `upgrade.blood` | Finding and installing new versions of Bloodex |
| `install.blood` | Downloads, checksums, installing and removing |
| `social.blood` | GitHub figures, project descriptions and saved preferences |
| `ui.blood`, `view.blood`, `art.blood` | App state, screens, and images |
| `assets/details.json` | The description and features on each project page |
| `assets/github.json` | Offline copy of stars, licenses and release dates |
| `registry/` | Community submissions and the script that checks them |
| `website/` | The website generator |

## Build

`./build.sh` checks, lints and tests the code, builds `target/release/bloodex`, then puts the fonts, icons, screenshots and catalog inside it with `objcopy`. The first build downloads the locked Blood packages and any icon that isn't in the repository. Each icon is checked against the SHA-256 in `assets/icons/sources.txt`.

On Ubuntu 24.04 the program links to `libwayland-client0`, `libxkbcommon0`, `libxcb-randr0`, `libfreetype6`, `libharfbuzz0b` and `libfontconfig1`, which a desktop install already has.

## Releasing

Change `version` in `package.blood`, commit, then push a matching tag:

```sh
git tag v0.1.2
git push origin main v0.1.2
```

[`release.yml`](../.github/workflows/release.yml) checks, tests and builds the app on Ubuntu 24.04 and Windows, then adds `bloodex`, `bloodex.exe`, their checksums and `bloodex-setup.exe` to a release for that tag. It stops if the tag and `package.blood` disagree. Pull requests that touch the app run the same build without releasing. You can also start one from the Actions tab and take the file from the run's page.

The workflow lists every library the build needs, including `wgpu-native`, so it doubles as a recipe for a fresh machine.

## Where data is kept

Everything is under `~/.local/share/bloodex`, with links to installed commands in `~/.local/bin`. Early builds used `~/.local/share/bloodbank`. The first start moves that folder and leaves a link in its place, so older installs keep working.

- `catalog.json`: listings fetched since the last build
- `github.json`: GitHub figures
- `settings.json`: preferences
- `saved`: bookmarks

Bloodex falls back to the bundled copies when a cache is missing or damaged.

## Updating itself

Every few hours, and when it opens, the app asks GitHub for the newest `v*` release. If it's newer, the sidebar and Settings offer it. `bloodex update` does the same from a terminal. The new file has to match the release's `bloodex.sha256`, start, and report the right version before it replaces the running one. The version comes from `package.blood`; `build.sh` puts it inside the executable, so a development build never updates.

## Icons

`assets/icons/sources.txt` lists every project icon with its SHA-256 and where it came from. Files that Blood's SVG renderer can't draw, and formats it can't read, have a PNG in `assets/icons/rendered`. A project without an icon of its own gets one drawn by `art.blood`. The website uses the same pictures through `bloodex catalog --icons`.

## Installing

Direct installs are Linux x86-64 releases from [Anomaly](https://anoma.ly) or a project's GitHub Releases, each pinned by version and SHA-256. A command-line install keeps one executable, or its whole folder if the entry says `bundle`. A desktop app keeps its libraries beside it in a versioned folder. Links inside archives are skipped. Tools without a pinned release open the maintainer's guide instead.

### On Windows

`windows.blood` has what only Windows needs. `assets/windows.json` pins the Windows download of each project: version, SHA-256 and where the program sits in the archive. Run `python3 registry/windows.py target/release/bloodex` after changing a pinned release; it downloads every file and writes the list again. A project that isn't on it opens its own page instead of installing.

Installs go to `AppData\Local\Bloodex`, one folder per version. `bin` holds a small `.cmd` file for each command, and the first command-line install puts that folder on the user's `PATH`.

`build.sh` works in Git Bash, with Blood, LLVM and the Windows SDK installed. A Windows program can't carry hundreds of extra sections, so `tools/pack.py` puts the pictures and fonts behind it. `tools/setup.iss` is the installer, and `tools/shoot.ps1` clicks through the app and saves screenshots, which the Release workflow keeps on the run's page.

## Catalog updates

The app downloads `catalog.json` from this repository's `registry` release when it starts, or when you choose **Settings → Refresh now**. New listings appear right away. Changes to existing ones show up after a restart. An update never installs or upgrades anything. Icons of submitted projects come from `registry/icons` on `main`; the catalog lists each one's SHA-256, and a file that doesn't match is thrown away. Their screenshots work the same way from `registry/screenshots`, but each is downloaded the first time its page is opened.

The release is published by [`catalog.yml`](../.github/workflows/catalog.yml) after the owner merges a submission. [The registry guide](../registry/README.md) walks through reviewing one.

Star counts are refreshed through the GitHub CLI if you're signed in to it. Without it you see the bundled figures. Tools that live in the main Blood repository show that repository's stars on their page, labeled "Blood repo stars", and no count on their cards.

## Website

```sh
python3 website/build.py
```

Needs Python 3.12+ and a finished `./build.sh`. Links leave out `.html`, so preview `website/dist` with a server that fills it in, as GitHub Pages does: `npx serve website/dist`. It has a page for every project and for every program with a counterpart.

`python3 website/platforms.py` refreshes `website/platforms.json`, which records the systems each project publishes downloads for. Put a `bloodex-setup.exe` or `bloodex-macos` beside `target/release/bloodex` and the download page offers it. Until then that system says "Coming soon".

[`website.yml`](../.github/workflows/website.yml) publishes the site to [bloodex.org](https://bloodex.org) after every release, when a submitted project is merged, and when something in `website/` changes on `main`. It builds from the released app, so the checksum on the download page is the released file's. While the version in `package.blood` has no release, it uses the newest build from `main` and the site says the download is coming.

The blood cells are drawn with WebGL in `website/cells.js`. They pause offscreen, hold still with reduced motion, lower their resolution and then hold still on slow graphics, and fall back to `still.jpg` without WebGL. Their icons are in `cells.jpg`, in the order listed in `build.py`.
