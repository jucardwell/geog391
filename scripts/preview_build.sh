#!/usr/bin/env bash
# Build the draft preview of the site in a Claude workspace (no GitHub round trip).
#
#   bash scripts/preview_build.sh
#
# 1. Installs Quarto (and, only if needed, a small R with knitr) under
#    /opt/tools if they are missing. A fresh workspace takes about 2 minutes;
#    after that a build takes about a minute.
# 2. Stops if a tutorial's R code changed and its stored results in _freeze/
#    are out of date (see scripts/stale_freeze.py and CONTRIBUTING.md).
# 3. Renders the whole site with `quarto render` (pages whose R code did not
#    change reuse _freeze/, so no R runs), adds the draft bar, and writes
#    _site/publish_manifest.json for publish_files.
set -euo pipefail
cd "$(dirname "$0")/.."

TOOLS=/opt/tools
QUARTO_VERSION=1.8.26
mkdir -p "$TOOLS"

if ! command -v quarto >/dev/null 2>&1; then
  if [ ! -x "$TOOLS/quarto-$QUARTO_VERSION/bin/quarto" ]; then
    echo "Installing Quarto $QUARTO_VERSION..."
    curl -sSfL -o "$TOOLS/quarto.tgz" \
      "https://github.com/quarto-dev/quarto-cli/releases/download/v$QUARTO_VERSION/quarto-$QUARTO_VERSION-linux-amd64.tar.gz"
    tar xzf "$TOOLS/quarto.tgz" -C "$TOOLS" && rm "$TOOLS/quarto.tgz"
  fi
  export PATH="$TOOLS/quarto-$QUARTO_VERSION/bin:$PATH"
fi

python3 -c "import cryptography, bs4" 2>/dev/null || pip install -q cryptography beautifulsoup4

set +e
STALE_JSON=$(python3 scripts/stale_freeze.py --json)
set -e
HEAVY=$(python3 -c "import json,sys; print(' '.join(json.loads(sys.argv[1])['heavy']))" "$STALE_JSON")
LIGHT=$(python3 -c "import json,sys; print(' '.join(json.loads(sys.argv[1])['light']))" "$STALE_JSON")

if [ -n "$HEAVY" ]; then
  cat <<EOF
These pages run R code that changed, and their stored results are out of date:
  $HEAVY
Push your branch. The "Refresh frozen results" GitHub workflow re-runs them and
commits the new _freeze/ files to your branch (about 15 minutes). Then
git pull and run this script again.
EOF
  exit 2
fi

if [ -n "$LIGHT" ]; then
  # These pages only show R code (eval: false), so a bare R with knitr renders them.
  if [ -z "${QUARTO_R:-}" ] && ! command -v Rscript >/dev/null 2>&1; then
    if [ ! -x "$TOOLS/r-lite/bin/R" ]; then
      echo "Installing a small R with knitr for: $LIGHT"
      if [ ! -x "$TOOLS/micromamba" ]; then
        curl -sSfL -o "$TOOLS/micromamba" \
          https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-linux-64
        chmod +x "$TOOLS/micromamba"
      fi
      MAMBA_ROOT_PREFIX="$TOOLS/mamba" "$TOOLS/micromamba" create -y -q -p "$TOOLS/r-lite" \
        -c conda-forge r-base r-knitr r-rmarkdown r-jsonlite >/dev/null
    fi
    export QUARTO_R="$TOOLS/r-lite/bin/R"
  fi
fi

if ls slides/*.pptx >/dev/null 2>&1 && command -v soffice >/dev/null 2>&1; then
  soffice --headless --convert-to pdf --outdir slides slides/*.pptx >/dev/null 2>&1 || true
fi

# Quarto reads the include files before its pre-render step runs.
python3 scripts/build_course.py
rm -rf _site
quarto render

python3 scripts/mark_preview.py _site ""
git rev-parse HEAD > _site/DRAFT_SOURCE_SHA.txt

python3 - <<'EOF'
import json, pathlib
site = pathlib.Path("_site").resolve()
files = [{"as": p.relative_to(site).as_posix(), "path": str(p)}
         for p in sorted(site.rglob("*")) if p.is_file() and p.name != "publish_manifest.json"]
(site / "publish_manifest.json").write_text(json.dumps(files, indent=1))
print(f"Preview built: {len(files)} files. publish_files list in _site/publish_manifest.json")
EOF

if [ -n "$(git status --porcelain _freeze)" ]; then
  echo "Note: _freeze/ changed. Commit it with your other changes."
fi
