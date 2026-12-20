"""List pages whose R results in _freeze/ are missing or out of date.

The site uses Quarto's `freeze: auto`. A page with R code is only re-run
when its .qmd changes; otherwise Quarto reuses the stored results in
_freeze/<page>/execute-results/html.json (its "hash" is the md5 of the
.qmd). This script finds the pages that would have to be re-run.

    python3 scripts/stale_freeze.py            # prints one line per stale page
    python3 scripts/stale_freeze.py --json     # {"light": [...], "heavy": [...]}

"light" pages have R chunks that are all `eval: false` (most homework pages),
so plain R with knitr renders them; no packages, data or internet needed.
"heavy" pages run real R code (the tutorials) and need the GitHub workflow
"Refresh frozen results" (see CONTRIBUTING.md).
Exit status is 0 when nothing is stale, 1 otherwise.
"""
import fnmatch
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHUNK = re.compile(r"^```\{r([^}]*)\}\s*$")
EVAL_FALSE = re.compile(r"\beval\s*=\s*(F|FALSE)\b")
OPT_EVAL_FALSE = re.compile(r"^#\|\s*eval:\s*false\s*$")


def render_patterns():
    """The project's render list from _quarto.yml (simple list form)."""
    text = (ROOT / "_quarto.yml").read_text(encoding="utf-8")
    m = re.search(r"^  render:\n((?:    - .*\n)+)", text, re.M)
    if not m:
        return ["*.qmd"], []
    inc, exc = [], []
    for line in m.group(1).splitlines():
        pat = line.strip()[2:].strip().strip('"').strip("'")
        (exc if pat.startswith("!") else inc).append(pat.lstrip("!"))
    return inc, exc


def pages():
    inc, exc = render_patterns()
    for path in sorted(ROOT.rglob("*.qmd")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("_", ".")) or "/_" in rel:
            continue
        if any(fnmatch.fnmatch(rel, p) for p in inc) and not any(fnmatch.fnmatch(rel, p) for p in exc):
            yield rel, path


def classify(text):
    """Return None (no R chunks), "light" or "heavy"."""
    lines = text.splitlines()
    found = False
    for i, line in enumerate(lines):
        m = CHUNK.match(line)
        if not m:
            continue
        found = True
        if EVAL_FALSE.search(m.group(1)):
            continue
        opts = []
        for nxt in lines[i + 1:]:
            if not nxt.startswith("#|"):
                break
            opts.append(nxt)
        if any(OPT_EVAL_FALSE.match(o) for o in opts):
            continue
        return "heavy"
    return "light" if found else None


def stale():
    out = {"light": [], "heavy": []}
    for rel, path in pages():
        data = path.read_bytes()
        kind = classify(data.decode("utf-8"))
        if kind is None:
            continue
        frozen = ROOT / "_freeze" / rel[:-4] / "execute-results" / "html.json"
        try:
            ok = json.loads(frozen.read_text(encoding="utf-8")).get("hash") == hashlib.md5(data).hexdigest()
        except (OSError, ValueError):
            ok = False
        if not ok:
            out[kind].append(rel)
    return out


if __name__ == "__main__":
    result = stale()
    if "--json" in sys.argv:
        print(json.dumps(result))
    else:
        for kind in ("light", "heavy"):
            for rel in result[kind]:
                print(f"{kind}\t{rel}")
    sys.exit(1 if result["light"] or result["heavy"] else 0)
