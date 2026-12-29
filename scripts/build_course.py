"""Build the course page pieces from the files in course/, quizzes/ and slides/.

Quarto runs this before every render (see pre-render in _quarto.yml), so the
schedule, tutorial index, readings list, homework list, case study dates and the
data behind "This week" are always rebuilt from the CSV files. Nothing here
needs to be edited by hand.

Outputs (all git-ignored):
  _generated/*.md    raw HTML blocks included by course_information.qmd, index.qmd (This Week) and tests.qmd
  assets/course.js   window.COURSE, read by assets/site.js in the browser
"""

import csv
import datetime as dt
import html
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "course"
GEN = ROOT / "_generated"



def read_csv(name):
    with open(COURSE / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def esc(s):
    return html.escape(s or "", quote=True)


def day_label(iso, end=None):
    if not iso:
        return "Exam slot"
    d = dt.date.fromisoformat(iso)
    if end:
        e = dt.date.fromisoformat(end)
        return f"{d:%b} {d.day}–{e.day}" if d.month == e.month else f"{d:%b} {d.day}–{e:%b} {e.day}"
    return f"{d:%a %b} {d.day}"


def raw(html_text):
    return "```{=html}\n" + html_text + "\n```\n"


def days_label(days):
    """Dates for an index card: "Wed Jan 6", or "Jan 27, 29 and Feb 1" for several days."""
    if len(days) < 2:
        return "".join(days)
    parts, month = [], None
    for d in days:
        _, m, n = d.split(" ")
        parts.append(n if m == month else f"{m} {n}")
        month = m
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def card(stop, unit, when, title, href):
    """One numbered card on an index page (Tutorials, Readings, Homework...)."""
    ucls, utag = (f" u{unit}", f'<span class="unit-tag">Unit {esc(unit)}</span>') if unit else ("", "")
    body = f'<span class="sheet-code">{utag}{esc(when)}</span><span class="sheet-title">{esc(title)}</span>'
    if href:
        return f'<a class="sheet{ucls}" data-stop="{stop}" href="{href}">{body}</a>'
    return f'<div class="sheet soon{ucls}" data-stop="{stop}">{body}<span class="muted">Coming soon</span></div>'


def main():
    GEN.mkdir(exist_ok=True)
    schedule = read_csv("schedule.csv")
    readings = {r["slug"]: r for r in read_csv("readings.csv")}
    tutorials = read_csv("tutorials.csv")
    tut_by_file = {t["file"]: t for t in tutorials}
    activities = read_csv("activities.csv")
    for a in activities:
        a["ready"] = (ROOT / f'{a["file"]}.qmd').exists()
        a["label"] = day_label(a["date"])
    act_by_date = {a["date"]: a for a in activities if a["ready"]}
    units = {u["unit_no"]: u for u in read_csv("units.csv")}
    homeworks = read_csv("homeworks.csv")
    hw_titles = {h["n"]: h["title"] for h in homeworks}
    hw_units = {h["n"]: h["unit"] for h in homeworks}

    # A tutorial counts as ready only once its .qmd exists.
    for t in tutorials:
        t["ready"] = (ROOT / f"{t['file']}.qmd").exists() and t["status"] == "ready"
        t["dates"] = [s["date"] for s in schedule if s["tutorial"] == t["file"]]
        t["label"] = days_label([day_label(d) for d in t["dates"]])
    tutorials.sort(key=lambda t: t["dates"][0] if t["dates"] else "9999")
    for r in readings.values():
        r["ready"] = (ROOT / f"reading-{r['slug']}.qmd").exists() and r["status"] == "ready"

    # Slides: slides/2027-02-12.pdf (or .pptx if CI has not converted it).
    slides = {}
    for p in sorted((ROOT / "slides").glob("*")):
        m = re.match(r"(\d{4}-\d{2}-\d{2})", p.name)
        if m and p.suffix.lower() in (".pdf", ".pptx"):
            if m.group(1) not in slides or p.suffix.lower() == ".pdf":
                slides[m.group(1)] = f"slides/{p.name}"
    # Live decks: course/slides.csv (date,url) points a day at Julia's Google Drive copy,
    # so her Drive edits show up for students right away. It wins over a file in slides/.
    live = ROOT / "course" / "slides.csv"
    if live.exists():
        with open(live, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("date") and row.get("url"):
                    slides[row["date"].strip()] = row["url"].strip()

    # Schedule section labels -> the reading's real headings (label shown, first heading linked).
    SECTIONS = {
        ("quantitative-revolution", "part 1 (the revolution)"): "Overview through The Quantitative Revolution",
        ("quantitative-revolution", "part 2 (critiques)"): "Critiques of the Quantitative Revolution and Legacy",
        ("introduction-to-space", "Overview and Spatial is Special"): "Overview and Spatial is Special",
        ("introduction-to-space", "data sources, categories, vector and raster"): "What Is Spatial Data? through Data Quality",
        ("describing-spatial-data", "part 1 (mapping)"): "Mapping Areal Data",
        ("describing-spatial-data", "part 2 (centrography)"): "Spatial Descriptive Statistics",
        ("probability", "Overview, Distributions"): "Overview and Probability Distributions",
        ("probability", "Simple Event Probabilities"): "The Binomial Distribution through Simple Event Probabilities",
        ("probability", "Natural Samples"): "A Note on Natural Samples in Geography",
        ("sampling-and-estimation", "part 1"): "Overview through The Sampling Distribution",
        ("sampling-and-estimation", "part 2"): "Confidence Intervals",
        ("hypothesis-testing", "part 1"): "Overview through T-Tests",
        ("hypothesis-testing", "part 2"): "Chi-Square Tests through Statistical Significance vs. Practical Importance",
        ("point-pattern-analysis", "Overview, Poisson and CSR"): "Overview and The Poisson Distribution and Complete Spatial Randomness (CSR)",
        ("point-pattern-analysis", "Minimal Workflow"): "A Minimal Workflow for Diagnosing Structure in Point Pattern Data through Scale and the Study Window",
        ("spatial-modeling", "Defining Neighborhoods, Moran's I"): "Overview through Moran's I",
        ("spatial-modeling", "LISA and Gi*"): "Local Indicators of Spatial Autocorrelation (LISA) through Getis-Ord Gi* Hot Spot Analysis",
        ("spatial-modeling", "Need for a Spatial Model"): "Spatial Modeling through Determining the Need for a Spatial Model",
        ("spatial-modeling", "SLM, SEM"): "Spatial Models and Interpreting and Comparing Models",
        ("beyond-one-model", "part 1 (GWR)"): "Geographically Weighted Regression (GWR)",
        ("beyond-one-model", "part 2 (clustering and PCA)"): "Geodemographic Clustering through Combining Variables: Principal Component Analysis",
        ("continuous-surfaces", "intro and IDW"): "Overview through Deterministic Method: Inverse Distance Weighting (IDW)",
        ("continuous-surfaces", "kriging and covariates"): "Moving from Deterministic to Probabilistic through Covariates",
    }

    def anchor(heading):
        # Pandoc's automatic heading id
        h = re.sub(r"[^\w\s-]", "", heading.lower()).strip()
        return re.sub(r"\s+", "-", h)

    def section_numbers(slug):
        """Heading text -> section number ("3", "3.2", "3.2.1"), as Quarto numbers the reading page."""
        nums, count = {}, [0, 0, 0]
        path = ROOT / f"reading-{slug}.qmd"
        if not path.exists():
            return nums
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^(#{2,4}) (.+?)\s*(\{[^}]*\})?\s*$", line)
            if not m or (m.group(3) and "unnumbered" in m.group(3)):
                continue
            level = len(m.group(1)) - 2
            count[level] += 1
            for k in range(level + 1, 3):
                count[k] = 0
            nums[m.group(2).replace("\\*", "*")] = ".".join(str(c) for c in count[:level + 1])
        return nums

    def section_link(slug, section):
        label = SECTIONS.get((slug, section), section)
        parts = re.split(r" (through|and) (?=[A-Z])", label, maxsplit=1)
        first = parts[0]
        nums = section_numbers(slug)
        if len(parts) == 3 and parts[0] in nums and parts[2] in nums:
            a, b = nums[parts[0]], nums[parts[2]]
            label = f"Sections {a}\u2013{b}" if parts[1] == "through" else f"Sections {a} and {b}"
        elif label in nums:
            label = f"Section {nums[label]}"
        else:
            print(f"build_course: no section number for {slug}: {label}")
        return label, "#" + anchor(first)

    def reading_items(field):
        out = []
        for item in filter(None, (field or "").split(";")):
            item = item.strip()
            if item.startswith("text:"):
                out.append({"title": item[5:], "href": ""})
            elif item.startswith("link:"):
                title, _, url = item[5:].partition("|")
                out.append({"title": title, "href": url, "external": True})
            else:
                slug, _, section = item.partition("#")
                r = readings.get(slug)
                if not r:
                    continue
                label, frag = section_link(slug, section) if section else ("", "")
                out.append({"title": r["title"], "slug": slug, "section": label,
                            "href": f"reading-{slug}.html{frag}" if r["ready"] else "",
                            "page": f"reading-{slug}.html" if r["ready"] else "",
                            "soon": not r["ready"]})
        return out

    rows = []
    for s in schedule:
        t = tut_by_file.get(s["tutorial"])
        rows.append({
            "n": s["n"], "date": s["date"], "end": s["end_date"], "week": s["week"],
            "unit": s["unit_no"], "concept": s["concept"], "kind": s["kind"],
            "topic": s["topic"], "in_class": s["in_class"], "lab": s["lab"],
            "due": s["due"], "note": s["note"],
            "label": day_label(s["date"], s["end_date"]),
            "readings": reading_items(s["readings"]),
            "tutorial": ({"file": t["file"], "title": t["title"],
                          "href": f"{t['file']}.html" if t["ready"] else ""} if t else None),
            "activity": ({"file": act_by_date[s["date"]]["file"], "title": act_by_date[s["date"]]["title"],
                          "href": f'{act_by_date[s["date"]]["file"]}.html'} if s["date"] in act_by_date else None),
            "slides": slides.get(s["date"], ""),
        })

    # Case studies are numbered in schedule order; their prep day is the "prep" row before.
    cases, prep = [], None
    for r in rows:
        if r["kind"] == "prep":
            prep = r
        elif r["kind"] == "case":
            cases.append({"n": len(cases) + 1, "date": r["date"], "label": r["label"],
                          "prep": prep["label"] if prep else "", "unit": r["unit"],
                          "unit_name": units[r["unit"]]["name"],
                          "covers": units[r["unit"]]["concepts"], "note": r["note"]})
            prep = None
    case_of_date = {c["date"]: c["n"] for c in cases}

    # Homework: due date from the due column.
    def hw_href(n):
        return f"homework_{n}.html" if (ROOT / f"homework_{n}.qmd").exists() else ""
    labs = {n: {"n": n, "title": hw_titles.get(n, f"Homework {n}"), "workshop": "", "due": "",
                "href": hw_href(n)} for n in hw_titles}
    for r in rows:
        if r["lab"] in labs and not labs[r["lab"]]["workshop"]:
            labs[r["lab"]]["workshop"] = r["label"]
        for part in (r["due"] or "").split(";"):
            m = re.match(r"HW (\d+)", part.strip())
            if m and m.group(1) in labs:
                labs[m.group(1)]["due"] = r["label"]

    def due_one(due):
        m = re.match(r"HW (\d+)", due or "")
        if m and hw_href(m.group(1)):
            return f'<a href="{hw_href(m.group(1))}">HW {m.group(1)}</a>'
        return esc(due)

    def due_html(due):
        return "<br>".join(due_one(d.strip()) for d in (due or "").split(";")) if due else ""


    def readings_html(items):
        parts = []
        for it in items:
            if it["href"]:
                title = esc(it["title"]) + (f', {esc(it["section"])}' if it.get("section") else "")
                parts.append(f'<a href="{esc(it["href"])}">{title}</a>')
            elif it.get("soon"):
                parts.append(f'{esc(it["title"])} <span class="muted">(coming soon)</span>')
            else:
                parts.append(esc(it["title"]))
        return "<br>".join(parts)

    # ---- Schedule table -------------------------------------------------
    out = ['<div class="schedule-scroll"><table class="schedule">',
           '<thead><tr><th>Date</th><th><span class="visually-hidden">Concept</span></th><th>Topic</th><th>In Class</th>'
           '<th>Read Before Class</th><th>Due</th></tr></thead><tbody>']
    cur_unit = None
    for r in rows:
        if r["unit"] and r["unit"] != cur_unit and r["kind"] != "final":
            cur_unit = r["unit"]
            out.append(f'<tr class="unit u{esc(cur_unit)}"><td colspan="6"><span class="unit-no">Unit {esc(cur_unit)}</span> '
                       f'{esc(units[cur_unit]["name"])}</td></tr>')
        k = r["kind"]
        cls = f"k-{k} u{cur_unit}" if cur_unit else f"k-{k}"
        if "no class meeting" in r["note"]:
            cls += " k-off"  # a day students work on their own is hatched like a day off
        if k == "off":
            out.append(f'<tr class="{cls}"><td>{esc(r["label"])}</td><td></td>'
                       f'<td colspan="3"><em>{esc(r["topic"])}</em></td><td>{due_html(r["due"])}</td></tr>')
            continue
        # The topic itself links to the day's slides (Julia: no separate "Slides" link).
        if r["slides"]:
            topic = f'<b><a class="slides-link" data-date="{r["date"]}" href="{esc(r["slides"])}">{esc(r["topic"])}</a></b>'
        else:
            topic = f'<b>{esc(r["topic"])}</b>'
        extra = []
        if k == "case":
            extra.append(f'<a href="tests.html#test-{case_of_date[r["date"]]}">Study guide</a>')
        if extra:
            topic += '<span class="row-links">' + "".join(extra) + '</span>'
        # The In Class text itself links to the day's tutorial or activity page.
        href = (r["tutorial"] or {}).get("href") or (r["activity"] or {}).get("href")
        inclass = f'<a href="{href}">{esc(r["in_class"])}</a>' if href and r["in_class"] else esc(r["in_class"])
        if r["note"]:
            inclass += f' <span class="muted">({esc(r["note"])})</span>'
        concept = esc(r["concept"]) if k != "final" else "Final"
        out.append(f'<tr class="{cls}" data-date="{r["date"]}">'
                   f'<td>{esc(r["label"])}</td><td class="concept">{concept}</td><td>{topic}</td>'
                   f'<td>{inclass}</td><td>{readings_html(r["readings"])}</td>'
                   f'<td>{due_html(r["due"])}</td></tr>')
    out.append("</tbody></table></div>")
    meetings = sum(1 for r in rows if r["n"])
    (GEN / "schedule.md").write_text(raw("\n".join(out)), encoding="utf-8")

    # ---- Tutorials index --------------------------------------------------
    # Unit of each tutorial and activity = unit of the first class day that uses it.
    unit_of = {}
    for r in rows:
        for key in ("tutorial", "activity"):
            if r[key] and r["unit"]:
                unit_of.setdefault(r[key]["file"], r["unit"])

    out = ['<div class="sheet-index">']
    for stop, t in enumerate(tutorials, 1):
        out.append(card(stop, unit_of.get(t["file"]), t["label"], t["title"],
                        f'{t["file"]}.html' if t["ready"] else ""))
    out.append("</div>")
    (GEN / "tutorials.md").write_text(raw("\n".join(out)), encoding="utf-8")

    # ---- In-class activities index -----------------------------------------
    out = ['<div class="sheet-index">']
    # listed = no keeps a page off this index; the Schedule still links to it.
    for stop, a in enumerate([a for a in activities if a["ready"] and a["listed"] != "no"], 1):
        out.append(card(stop, unit_of.get(a["file"]), a["label"], a["title"], f'{a["file"]}.html'))
    out.append("</div>")
    (GEN / "activities.md").write_text(raw("\n".join(out)), encoding="utf-8")

    # ---- Readings index ---------------------------------------------------
    used = {}
    for r in rows:
        for it in r["readings"]:
            if it.get("slug"):
                used.setdefault(it["slug"], []).append(r)
    out = ['<div class="sheet-index">']
    for stop, r in enumerate(readings.values(), 1):
        days = used.get(r["slug"], [])
        out.append(card(stop, days[0]["unit"] if days else "", days_label([d["label"] for d in days]), r["title"],
                        f'reading-{r["slug"]}.html' if r["ready"] else ""))
    out.append("</div>")
    (GEN / "readings.md").write_text(raw("\n".join(out)), encoding="utf-8")

    # ---- Homework index ---------------------------------------------------
    # The unit comes from homeworks.csv, because some homework is due after its unit ends.
    out = ['<div class="sheet-index">']
    for l in labs.values():
        out.append(card(l["n"], hw_units.get(l["n"]), f'Due {l["due"]}' if l["due"] else "", l["title"], l["href"]))
    project = next((r for r in rows if "Final project" in (r["due"] or "")), None)
    if project:
        out.append(card(len(labs) + 1, project["unit"], f'Due {project["label"]}',
                        "Final Project: Segregation in Two Formerly Redlined Cities", "final_project.html"))
    out.append("</div>")
    (GEN / "homework.md").write_text(raw("\n".join(out)), encoding="utf-8")

    # ---- Report template code (report_templates.qmd) -----------------------
    # Escaped by hand so that knitr does not run the chunks inside the templates.
    for name, label in (("report_template", "report template"), ("report_template_themes", "theme template"),
                        ("example_report", "example report")):
        code = esc((ROOT / "assets" / f"{name}.Rmd").read_text(encoding="utf-8")).replace("`", "&#96;")
        (GEN / f"{name}.md").write_text(raw(
            f'<div class="rmd-actions"><a class="rmd-button" href="assets/{name}.Rmd" download>Download the {label}</a>'
            f'<button type="button" class="rmd-button" data-copy="{name}-code">Copy the {label}</button>'
            f'<span class="rmd-msg" role="status"></span></div>\n'
            f'<pre class="ai-template rmd-code" id="{name}-code" tabindex="0" role="region" '
            f'aria-label="Code for the {label}">{code}</pre>'), encoding="utf-8")

    # ---- Case study legend boxes -----------------------------------------
    for c in cases:
        box = (f'<div class="legend-box"><div class="legend-title">Test {c["n"]}</div>'
               f'<span>Prep day, {esc(c["prep"])}</span>'
               f'<span>Test, {esc(c["label"])}</span></div>'
               f'<p>Covers {esc(c["covers"])}.</p>')
        (GEN / f"case_{c['n']}.md").write_text(raw(box), encoding="utf-8")

    # ---- This week section shell (filled in by site.js) -------------------
    svg = (ROOT / "assets" / "contours.svg").read_text(encoding="utf-8")
    week = ('<section id="this-week" class="this-week">'
            '<div class="week-head"><h2>This Week</h2><span class="week-label"></span>'
            '</div><div class="week-days">'
            '</div></section>')
    (GEN / "week.md").write_text(raw(week), encoding="utf-8")

    # ---- Data for the browser ---------------------------------------------
    quizzes = {}
    for p in sorted((ROOT / "quizzes").glob("*.json")):
        quizzes[p.stem] = json.loads(p.read_text(encoding="utf-8"))
    palettes = json.loads((COURSE / "palettes.json").read_text(encoding="utf-8")) if (COURSE / "palettes.json").exists() else {}
    data = {"rows": rows, "contours": svg,
            "contourColors": [v["--t-plan-edge"] for v in palettes.values()], "units": units, "cases": cases,
            "readings": list(readings.values()),
            "tutorials": tutorials, "activities": activities, "quizzes": quizzes,
            "homeworks": list(labs.values())}
    (ROOT / "assets" / "course.js").write_text(
        "window.COURSE = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"build_course: {meetings} meetings, {len(cases)} tests, "
          f"{len(slides)} slide decks, {len(quizzes)} quizzes")


if __name__ == "__main__":
    main()
