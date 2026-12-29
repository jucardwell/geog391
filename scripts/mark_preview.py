"""Mark the rendered draft site as a private preview.

Used by .github/workflows/publish.yml after the draft branch renders.
Adds a noindex tag and a "Draft preview" bar to every page so the
preview is never mistaken for (or indexed as) the live site.

    python scripts/mark_preview.py <preview_dir> <run_url>
    python scripts/mark_preview.py --failed <preview_dir> <run_url>
"""
import datetime
import pathlib
import re
import sys
from zoneinfo import ZoneInfo

LIVE = "https://jucardwell.github.io/geog391/"
args = sys.argv[1:]
failed = "--failed" in args
args = [a for a in args if a != "--failed"]
root = pathlib.Path(args[0])
run_url = args[1] if len(args) > 1 else ""
stamp = datetime.datetime.now(ZoneInfo("America/New_York")).strftime("%b %-d, %Y at %-I:%M %p Eastern")

META = '<meta name="robots" content="noindex, nofollow">'
BAR = (
    '<div role="note" aria-label="Draft preview notice" style="position:fixed;left:0;right:0;bottom:0;'
    'z-index:10000;background:#7a2e0e;color:#ffffff;font-family:Calibri,Carlito,Arial,sans-serif;'
    'font-size:15px;padding:6px 12px;text-align:center;">'
    f"Draft preview, built {stamp}. Students do not see this version. "
    f'<a href="{LIVE}" style="color:#ffffff;text-decoration:underline;">Open the live site</a>'
    "</div>"
)

if failed:
    root.mkdir(parents=True, exist_ok=True)
    (root / "index.html").write_text(
        f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">{META}<title>Draft preview did not build</title></head>
<body style="font-family:Calibri,Carlito,Arial,sans-serif;max-width:40rem;margin:3rem auto;">
<h1>The draft preview did not build</h1>
<p>The draft branch failed to render on {stamp}. The live site was not affected.</p>
<p><a href="{run_url}">See what went wrong in the build log</a></p>
</body></html>
""",
        encoding="utf-8",
    )
    sys.exit(0)

SEARCH = ('<meta name="claude:search" content="Private draft preview of the GEOG 391 Quantitative '
          'Methods in Geography course website. Browse every page of the draft before it is published to the '
          'live site. Topographic map sheet styling with a draft preview bar along the bottom.">')

for page in root.rglob("*.html"):
    html = page.read_text(encoding="utf-8")
    if META not in html:
        html = re.sub(r"<head(\s[^>]*)?>", lambda m: m.group(0) + META, html, count=1)
    if page == root / "index.html" and "claude:search" not in html:
        html = html.replace("</title>", "</title>" + SEARCH, 1)
    # Padding on body (not a spacer div) keeps the page footer, which site.js
    # moves to the end of body, clear of the bar.
    # The bar goes last in the page so skip links and headings stay first in
    # reading order; it is pinned to the bottom of the window by CSS.
    html = html.replace("</body>", '<style>body{padding-bottom:48px}</style>' + BAR + "</body>", 1)
    # The private preview runs in one frame, so a new tab may not open. Open the
    # example report in place there, with a link back.
    html = re.sub(r'(<a [^>]*href="[^"]*assets/example_report\.html"[^>]*?) target="_blank"', r"\1", html)
    if page.name == "example_report.html":
        html = html.replace("Draft preview, built", '<a href="../command.html#r-markdown-reports" '
                            'style="color:#ffffff;text-decoration:underline;">Back to the Command Compendium</a>. '
                            "Draft preview, built", 1)
    page.write_text(html, encoding="utf-8")
