"""Run after Quarto renders the site: line up code, lock tutorial answer keys, fix accessibility gaps."""
import pathlib
import runpy

# Before the lock, so the answer keys are lined up too.
columns = pathlib.Path(__file__).with_name("calibri_columns.py")
if columns.exists():
    runpy.run_path(str(columns), run_name="__main__")

lock = pathlib.Path(__file__).with_name("lock_keys.py")
if lock.exists():
    runpy.run_path(str(lock), run_name="__main__")

a11y = pathlib.Path(__file__).with_name("a11y_fix.py")
if a11y.exists():
    runpy.run_path(str(a11y), run_name="__main__")

# Cache-busting: point every page at site.js and course.js with a hash of their
# contents, so browsers never pair a new page with an old cached script.
import hashlib, os
site = pathlib.Path(os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", "_site"))
tags = {}
for name in ("course.js", "site.js"):
    f = site / "assets" / name
    if f.exists():
        tags[name] = hashlib.sha1(f.read_bytes()).hexdigest()[:10]
if tags:
    for page in site.rglob("*.html"):
        txt = page.read_text(encoding="utf-8")
        new = txt
        for name, h in tags.items():
            new = new.replace(f'assets/{name}"', f'assets/{name}?v={h}"')
        if new != txt:
            page.write_text(new, encoding="utf-8")
    print("post_render: versioned " + ", ".join(f"{k}?v={v}" for k, v in tags.items()))
