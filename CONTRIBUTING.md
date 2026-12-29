# How changes reach the course site

The live site (https://jucardwell.github.io/geog391/) is built from `main`.
All work collects on the long-lived `draft` branch first, and the live site
only changes when Julia says "publish".

## Everyday changes

1. Branch off `draft`, not `main`.
2. Open the pull request into `draft`. Merging into `draft` is fine without
   asking each time.
3. Build the preview in your own workspace and republish Julia's private
   Claude artifact "GEOG391 draft site"
   (https://claude.ai/artifact/RX7q4CCvXwsnBEPcC5gU6Y, slug
   `c68fd963-7b47-49f6-a504-756442fbd905`). This is the only draft preview;
   there is no github.io preview. Do this from your branch as soon as your
   edit is made, and again after it merges into `draft`. Never wait on GitHub
   for it.
   - First `git fetch origin draft && git merge origin/draft`, so the preview
     shows everything already on `draft` plus your change. Other threads
     publish to the same artifact.
   - Run `bash scripts/preview_build.sh` from the repo. It installs Quarto
     (first run only, about 2 minutes), runs `scripts/build_course.py`,
     renders the whole site, adds the "Draft preview" bar, and writes
     `_site/publish_manifest.json`, the file list for `publish_files`.
   - Call `get_artifact` for the slug to get the live version, then
     `publish_files` with that slug, `base_version`, `mode: "replace"`, and
     the files from the manifest (`as` = path inside `_site/`, `path` =
     absolute path). If there are more than 256 files, send the first 256
     with `mode: "replace"` and the rest in a second call (default patch
     mode) using the new version.
   - Open the changed pages of the build in Playwright before telling Julia.
   - Keep links inside the site relative (`readings.html`, not
     `/readings.html`), or they break inside the artifact.

### Pages with R code (`_freeze/`)

The site uses Quarto's `freeze: auto`. Each page's R results are stored in
`_freeze/` and reused until that page's `.qmd` changes, so most builds run
no R at all. The tutorials' R code needs CRAN packages (GWmodel, sfdep) and
Google Drive data that a Claude workspace cannot reach, so:

- If you change a tutorial (or any page whose R code runs), the build script
  stops and names the page. Push your branch. The "Refresh frozen results"
  workflow (`.github/workflows/freeze.yml`) re-runs only those pages and
  commits the new `_freeze/` files to your branch (about 15 minutes). Then
  `git pull` and run the build script again.
- Homework pages and the Command Compendium only show R code
  (`eval: false`), so the build script renders them itself with a small R
  install. Commit the `_freeze/` changes it makes along with your edit.
- `python3 scripts/stale_freeze.py` lists the pages whose stored results are
  out of date.
- To re-run every page (for example after a dataset on Drive changed), run
  the "Refresh frozen results" workflow by hand with "refresh_all" ticked.

Julia's approval rule still applies: each tutorial, homework, reading and
in-class activity needs her individual approval before it reaches `main`.
Reading quizzes ship with their reading.

## Publishing

Never open a pull request into `main`, and never push to `main`, unless Julia
has said "publish". Then:

1. Open one pull request from `draft` into `main` titled "Publish draft",
   listing what changed since the last publish.
2. Merge it with a merge commit (not squash), so `draft` and `main` keep a
   shared history.
3. The live site rebuilds from `main` automatically.

If an urgent fix ever goes straight to `main`, merge `main` back into `draft`
right after so the two do not drift apart.

## How the build works

`.github/workflows/publish.yml` builds the live site from `main` only and
deploys it to GitHub Pages. It ignores `_freeze/` and re-runs every page's R
code. `.github/workflows/freeze.yml` only refreshes `_freeze/` on `draft`
and `claude/**` branches. `scripts/preview_build.sh` builds the draft preview
in a Claude workspace and runs `scripts/mark_preview.py` (noindex tag and
preview bar). Nothing from `draft` reaches github.io. The old `draft-site`
branch is no longer updated.
