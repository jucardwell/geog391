# How changes reach the course site

The live site (https://jucardwell.github.io/geog391/) is built from `main`.
All work collects on the long-lived `draft` branch first, and the live site
only changes when Julia says "publish".

## Everyday changes

1. Branch off `draft`, not `main`.
2. Open the pull request into `draft`. Merging into `draft` is fine without
   asking each time.
3. Every push to `draft` rebuilds the private draft preview (about 15 minutes):
   https://jucardwell.github.io/geog391/draft-preview-k7w2q9/
   Every page there has a "Draft preview" bar at the bottom and is marked
   noindex. The live site is not changed by a draft build.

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

`.github/workflows/publish.yml` renders `main` into the site root and `draft`
into `draft-preview-k7w2q9/`, then deploys both together. It runs on pushes to
`main` and, through the tiny `draft-changed.yml` workflow, on pushes to
`draft` (GitHub Pages only deploys from `main`, so a draft push hands off).
If the draft fails to render, the live site still deploys and the preview
page links to the failed build log.
