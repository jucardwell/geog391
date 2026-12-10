# How changes reach the course site

The live site (https://jucardwell.github.io/geog391/) is built from `main`.
All work collects on the long-lived `draft` branch first, and the live site
only changes when Julia says "publish".

## Everyday changes

1. Branch off `draft`, not `main`.
2. Open the pull request into `draft`. Merging into `draft` is fine without
   asking each time.
3. Every push to `draft` runs the "Draft changed" workflow (about 15
   minutes). It renders the draft site and force-pushes the rendered files
   to the `draft-site` branch, with a "Draft preview" bar on every page.
4. Then refresh Julia's private Claude artifact "GEOG391 draft site"
   (https://claude.ai/artifact/RX7q4CCvXwsnBEPcC5gU6Y, slug
   `c68fd963-7b47-49f6-a504-756442fbd905`). This is the only draft preview;
   there is no github.io preview.
   - Wait until the "Draft changed" run for your commit has succeeded
     (`draft-site/DRAFT_SOURCE_SHA.txt` names the draft commit it was built from).
   - Clone the branch outside the repo and outside /tmp, for example
     `git clone --depth 1 -b draft-site https://github.com/jucardwell/geog391.git ~/draftsite && rm -rf ~/draftsite/.git`.
   - Call `get_artifact` for the slug to get the live version, then
     `publish_files` with that slug, `base_version`, `mode: "replace"`, and
     every file in the folder (`as` = its path relative to the folder).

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
deploys it to GitHub Pages. `.github/workflows/draft-changed.yml` runs on
pushes to `draft`, renders it, runs `scripts/mark_preview.py` (noindex tag
and preview bar), and saves the output on the `draft-site` branch. Nothing
from `draft` reaches github.io.
