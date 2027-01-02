<p align="center">
  <img src=".github/images/banner.jpg" alt="Bloodex, the index of apps written in Blood. Red blood cells carry app icons across a black background.">
</p>

<p align="center">
  <b>Find apps written in <a href="https://github.com/anomalyco/blood">Blood</a>, see what they can replace, and install them from one place.</b>
</p>

<p align="center">
  <a href="https://bloodex.org">Website</a> ·
  <a href="#get-it">Get it</a> ·
  <a href="#what-it-does">What it does</a> ·
  <a href="#in-the-terminal">In the terminal</a> ·
  <a href="#add-your-project">Add your project</a> ·
  <a href="docs/development.md">Development</a>
</p>

![The Discover page, with Bloodshot in the showcase and desktop apps below it](.github/images/discover.png)

People have written a file manager, an office suite, a web browser and a lot of command-line tools in Blood. They're spread over more than a hundred repositories. Bloodex collects them in one desktop app and tells you plainly what each one does.

It lists 161 projects today. 93 of them install with one click.

## What it does

**Starts from what you already use.** Search for Discord, Spotify or `grep` and you get the Blood project that does a similar job. Bloodex can also look at the commands on your PATH and suggest counterparts. That check stays on your computer.

**Tells you before you install.** Every project has a page with a written description, its features, a screenshot where there is one, the license, the last release and the things that might trip you up, like a missing library or an account you need.

![A project page with a screenshot, a description and a details panel](.github/images/project.png)

**Installs carefully.** Downloads are pinned to a SHA-256 checksum. If it doesn't match, nothing is installed. Apps go in your home folder, existing commands are left alone, and setup scripts inside archives are never run. You can remove an app from the same page you installed it.

**Works offline.** The catalog, icons and most screenshots are inside the program. You only need a connection to install something, refresh the list, or see the screenshot of a submitted project for the first time.

## Get it

| System | Status |
| --- | --- |
| Linux x86-64 | [Download](https://github.com/Agapenordev/bloodex/releases/latest) |
| Windows 10 and later, x86-64 | [Download](https://github.com/Agapenordev/bloodex/releases/latest) (`bloodex-setup.exe`) |
| macOS | Planned |

On Windows, run `bloodex-setup.exe`. It installs for your account only. It isn't signed yet, so Windows may warn you first: choose **More info**, then **Run anyway**.

On Linux, save the `bloodex` file, then:

```sh
mkdir -p ~/.local/bin
install -m 755 ~/Downloads/bloodex ~/.local/bin/bloodex
bloodex
```

On Linux it uses your graphics driver (Vulkan) and `curl`, which most desktops already have. This is an early release, so expect rough edges.

### Build it yourself

You need Blood 0.0.28, Python 3.10+, Clang 19+, binutils, curl, `wgpu-native` 29 and a few development packages. [`release.yml`](.github/workflows/release.yml) has the exact commands for Ubuntu 24.04, and it's what builds the download above.

```sh
git clone https://github.com/Agapenordev/bloodex
cd bloodex
./build.sh
target/release/bloodex
```

Not every project has a Windows build that Bloodex can install. The others, and macOS builds, are linked from their pages.

## In the terminal

The window and the command line are the same program.

```sh
bloodex search notes        # search the catalog
bloodex suggest             # match the commands you already have
bloodex info bgrep          # read about a project
bloodex install bgrep       # download, verify, install
bloodex list                # what you have installed
bloodex remove bgrep        # take it off again
bloodex sync                # fetch new listings
bloodex update              # get the newest Bloodex
```

## Add your project

If it's written in Blood and the source is public, it can be listed.

1. Add one small JSON file to [`registry/apps`](registry/apps), an icon to [`registry/icons`](registry/icons) and a screenshot to [`registry/screenshots`](registry/screenshots) if it has them.
2. Open a pull request.

The [submission guide](registry/CONTRIBUTING.md) has the format, an example to copy and a badge for your README if you'd like one. A maintainer reads the source and checks the claims before merging. That review isn't a security audit, so still look at a project before you trust it.

## Built with Blood

The app is written in Blood too, using its own UI toolkit. It has no browser engine inside. [bloodex.org](https://bloodex.org) is a static site generated from the same catalog, and the blood cells at the top of this page are a frame from its home page.

[`docs/development.md`](docs/development.md) covers the code layout, the build and how the catalog is published.

## Credits and license

The code is under the [MIT license](LICENSE). That doesn't cover the screenshots, icons and fonts, which keep their own licenses.

Every listed app belongs to its author. Screenshots and icons come from those projects, with sources in [`assets/previews/sources.txt`](assets/previews/sources.txt) and [`assets/icons/NOTICES.txt`](assets/icons/NOTICES.txt). Some interface effects are adapted from [SerumUI](https://github.com/rishabhx29/serumui) ([license](assets/SerumUI-LICENSE.txt)). The app uses [Inter](https://github.com/rsms/inter) and OpenMono, and the website uses Funnel and Geist Mono, all under the Open Font License.

Bloodex is an independent project and isn't run by the makers of Blood.
