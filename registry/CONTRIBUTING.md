# Submit a Blood project

Your upstream GitHub project must be publicly readable for automated checks. It doesn't have to be your own project.

A badge for your README is optional. If you'd like one:

[![Listed on Bloodex](https://img.shields.io/badge/Listed_on-Bloodex-d3263f)](https://github.com/Agapenordev/bloodex)

```md
[![Listed on Bloodex](https://img.shields.io/badge/Listed_on-Bloodex-d3263f)](https://github.com/Agapenordev/bloodex)
```

Fork this repository and add only `registry/apps/<name>.json`, plus an icon and a screenshot if you have them. Use [Timbre Blood](apps/timbre-blood.json) as a guide example. Give the primary alternative its product spelling, such as `Discord` or `Spotify`. Describe account, hardware and runtime requirements in `note`. Say when a client still needs the original service.

For a direct install, use this format and replace the example values with a real Linux x86-64 release. The tag must be `v<version>`.

```json
{
  "name": "my-player",
  "title": "My Player",
  "repo": "owner/my-player",
  "kind": "Desktop",
  "group": "Media",
  "alternative": "VLC • mpv",
  "instead": "VLC",
  "summary": "Play local videos with keyboard controls.",
  "features": ["Load subtitles from a file.", "Resume a video where you left off."],
  "note": "Requires Vulkan and a Wayland display.",
  "version": "1.0.0",
  "asset": "my-player-linux-x64.tar.gz",
  "folder": "bin/",
  "sha": "<64 lowercase hex characters from sha256sum>",
  "example": "my-player movie.mp4"
}
```

Use a lowercase name starting with a letter or digit, up to 32 characters. Dots, underscores and hyphens are allowed after the first character. Check [reserved names](reserved.txt) and the files in [`apps`](apps). The installed command is the name.

Choose a kind from `Desktop`, `CLI`, `Source`, `Library`, `Toolkit` or `Web app`. Choose a group from `Desktop`, `Files`, `Text`, `Data`, `Dev`, `Media` or `System`. Separate alternatives with ` • `. Set `instead` to one of them. Include up to six short features. Optional `about` is a longer description for the project's page, up to 600 bytes; without it the page shows `summary`. Use `"example": ""` when no command is relevant. Optional `output` should be real sample output without private data.

Direct installs support standalone Linux executables, AppImages and tar.gz archives. Set `folder` to the archive path before the executable, including the trailing slash. Omit it for a root executable. Desktop bundles must mark the main program executable. The download limit is 64 MiB for desktop tarballs and 32 MiB otherwise. CLI installs keep only the named binary. If yours needs the files around it, add `"bundle": true` to keep the whole folder; the limit is then 64 MiB.

For a guide, omit `sha`, `asset` and `folder`. Use an empty version and set `guide` to the GitHub project URL, optionally ending in `#install` or `#readme`. Web apps may use `https://OWNER.github.io/REPO/`.

To give the project its own icon, add `registry/icons/<name>.png` in the same pull request: a square PNG, 128 to 512 pixels wide and up to 100 KB. Use the project's real icon, and leave it out if there isn't one; Bloodex draws one instead.

To show a screenshot on the project's page, in the app and on the website, add `registry/screenshots/<name>.png` or `<name>.jpg`: one PNG or JPEG, 640 to 2560 pixels wide and up to 1 MB. A landscape picture of the real program works best. Leave out anything private, such as names, messages or file paths. Without one, the page just has no picture.

Run `python3 registry/catalog.py > /dev/null` to check the catalog locally. Open one pull request against `main`. Link your README, Blood sources and any release. Describe what you tested. Checks validate the manifest and pictures, that the project is public, and any release digest. Maintainers review the source, package contents, claims and requirements before deciding whether to merge. A listing is not a security guarantee.
