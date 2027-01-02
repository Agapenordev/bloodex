# Bloodex project submissions

The [registry](https://github.com/Agapenordev/bloodex/tree/main/registry) is open to anyone. Your project has to be public so GitHub Actions can read it and any release.

## Submit a project

Suppose you maintain a Blood app called My Player. Start with a guide listing if people need to build it themselves. For one-click installation, use the [release manifest format](CONTRIBUTING.md) instead.

1. Open [the registry's apps folder](https://github.com/Agapenordev/bloodex/tree/main/registry/apps). Choose **Add file → Create new file**. Name it `my-player.json`. Replace the sample values below, including both occurrences of `owner/my-player`.
2. Choose **Commit changes**. GitHub makes a fork for you.
3. If the project has an icon, open `registry/icons` in your fork on the same branch, choose **Add file → Upload files** and add `my-player.png`: square, 128 to 512 pixels wide, up to 100 KB.
4. If you want a screenshot on its page, do the same in `registry/screenshots` with `my-player.png` or `my-player.jpg`: 640 to 2560 pixels wide, up to 1 MB.
5. Open a pull request with base `main` and nothing else in it. Link the Blood source and instructions, then describe your Linux test and any limitations.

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
  "note": "Build from source. Requires Vulkan.",
  "guide": "https://github.com/owner/my-player#readme",
  "version": "",
  "example": ""
}
```

From a local checkout, start with `git switch -c add-my-player origin/main`. After adding the file, run `python3 registry/catalog.py > /dev/null`, commit only the manifest and its pictures, and push your branch. The local command checks the schema. The pull request also checks that the project is public and that any release matches.

## Change what is listed

This part is for the repository owner. Open the file on GitHub, choose the pencil, and commit to `main`. A few minutes later the app and the website show it. If something is wrong, such as a misspelled project, the [Catalog run](https://github.com/Agapenordev/bloodex/actions/workflows/catalog.yml) fails with the reason and the published list stays as it was.

**A project:** edit its file in [`apps`](apps), or delete it along with its line in [`order.txt`](order.txt). For a new release, change `version`, `asset` and `sha`. To move a project from a guide to an install, remove `guide` and add those three. `about` is the text on its page, and `topic` is a closer name for its category, like `Web browser`. For a new picture, add it to [`icons`](icons) or [`screenshots`](screenshots).

**Featured projects:** edit [`featured.json`](featured.json).

- `hero` is the banner on Discover. It shows the first three that the person's system can install, so a fourth covers Windows.
- `shelves` are the rows below it, in order. Give a row a `title` and a list of `apps`. It shows as many as fit, usually three or four, and skips any that are already in the banner or a row above. `look` is `pictures`, `cards` or `list`; `pictures` needs projects with a screenshot.
- A row with `auto` fills itself instead: `new` has the latest additions, `replace` has counterparts of commands the person already uses, and `tools` has other command-line tools.
- `website` has the picks on [bloodex.org](https://bloodex.org).

To add a row, for example:

```json
{ "title": "Games", "look": "pictures", "apps": ["hemoglobird", "bchess", "gambit"] }
```

[`order.txt`](order.txt) sets the order in the full list. Projects that aren't in it come last, newest at the end.

## Review and publish

Open [pull requests](https://github.com/Agapenordev/bloodex/pulls). Select the submission and check **Files changed** for exactly one manifest and at most its icon and screenshot, then **Checks** for the Catalog submission job. Review the public source, license, alternatives and setup requirements. For installs, compare the pinned filename, SHA-256, architecture and archive contents with the upstream release. Automated checks cannot establish whether software is safe.

For an AI-assisted review, give the reviewer the PR URL and ask it to compare the manifest with the README and release, flag unsupported claims, and report findings without running the upload or merging. Use **Review changes** to request corrections. The owner makes the final decision.

The repository owner merges the accepted PR into `main`. Check [Catalog runs](https://github.com/Agapenordev/bloodex/actions/workflows/catalog.yml) for a successful **publish** job. It uploads [apps.json](https://github.com/Agapenordev/bloodex/releases/download/registry/apps.json) to the `registry` release, with `catalog.json` and `index.json` for Bloodex 0.1.5 and older. If a different collaborator merges, the owner must run **Catalog → Run workflow** on `main`.

Use **Settings → Refresh now** or run `bloodex sync`, then `bloodex search my-player`. New listings and edits appear right away. The [website](https://bloodex.org) rebuilds itself after the publish job and lists the project a few minutes later.
