#!/usr/bin/env python3
"""Build Word copies of one class day's materials for Julia's Drive folder.

    python3 scripts/drive_export/export_day.py 2027-01-20 --ref origin/main --out /home/user/drive_out

Exports what course/schedule.csv lists for that date: reading (quiz at the end) + quiz key,
tutorial + answer key, in-class activity, homework due that day, and on test days the test,
its key and its study guide. Writes <out>/manifest.json (title, folder id, file ref, hash).
No R needed: tutorial output comes from the stored results in _freeze/.
On a no-class day it writes an empty manifest. Use --final after the last exam for the final
exam, its key and study guide, and the course-wide pages.
Slides are never exported (they already live in Drive).
"""
import argparse, csv, datetime, hashlib, html, json, pathlib, re, shutil, subprocess, sys, zipfile
import yaml

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent
SITE = "https://jucardwell.github.io/geog391/"
TESTS = pathlib.Path("/mnt/project-files/geog391/case_studies")
FOLDER = {
    "reading": "1Blur9kk9efc_zsFyGN4LuAEy4oEW-mDx",
    "quiz_key": "1nJ90Ti8QoW_UmLkJHOL7FOVzzMAgV87L",
    "tutorial": "18k_jwa9CVV9K3duBknxP2eYOsNi9MEZX",
    "tutorial_key": "1OBsp6LeELgRmjg-Wp42N0dzFBSmzMWHm",
    "homework": "157j-DPok2gDbEa6Jaw7Bj8KkbpAXlMGQ",
    "activity": "15Ak2JdHrqyecrjnDWpT3jnxmck7j7rY-",
    "test": "1vyb4EJ9rDMNZ0fmeUbWJlA-hyAUsD5np",
    "test_key": "1FIGPYyfD5sboHp0mBe7ILl670KP7Bzd4",
    "course": "1bWGdMM1ObTJBQaVUnSrqVMOyngSs9fAP",
}


class Exporter:
    def __init__(self, src, out):
        self.src, self.out, self.items = src, out, []
        self.vars = yaml.safe_load((src / "_variables.yml").read_text())
        self.sources = set()

    def rows(self, name):
        return list(csv.DictReader(open(self.src / f"course/{name}.csv", encoding="utf-8")))

    def read(self, rel):
        self.sources.add(rel)
        return (self.src / rel).read_text(encoding="utf-8")

    def page(self, rel):
        """(title, body) of a page, using stored R results when the page has R code."""
        raw = self.read(rel)
        stem = pathlib.Path(rel).stem
        m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
        title = str(yaml.safe_load(m.group(1)).get("title", "")) if m else ""
        body = raw[m.end():] if m else raw
        if re.search(r"^```\{r", raw, re.M):
            fz = self.src / f"_freeze/{stem}/execute-results/html.json"
            if not fz.exists():
                sys.exit(f"STOP: no stored results for {rel}")
            j = json.loads(fz.read_text())
            if j["hash"] != hashlib.md5(raw.encode()).hexdigest():
                sys.exit(f"STOP: stored results for {rel} are out of date")
            body = re.sub(r"^---\n.*?\n---\n", "", j["result"]["markdown"], flags=re.S)
            body = body.replace(f"{stem}_files/", f"_freeze/{stem}/")
        return title, body

    def clean(self, body):
        def include(m):
            return self.clean(self.page(m.group(1))[1])
        body = re.sub(r"\{\{< include (\S+) >\}\}", include, body)
        body = re.sub(r"\{\{< var (\w+) >\}\}", lambda m: str(self.vars[m.group(1)]), body)
        left = re.findall(r"\{\{<.*?>\}\}", body)
        if left:
            sys.exit(f"STOP: unhandled shortcodes {left[:3]}")
        body = re.sub(r"\]\((?!http|#|mailto)([\w-]+)\.(?:qmd|html)(#[\w-]+)?\)",
                      lambda m: f"]({SITE}{m[1]}.html{m[2] or ''})", body)
        return re.sub(r'(\{[^}\n]*?)\bfig-alt=', r"\1alt=", body)

    def html_to_md(self, body):
        """Generated course boxes are HTML; keep their text and links (as in the approved copies)."""
        def conv(m):
            h = re.sub(r'<div class="legend-title">.*?</div>', "", m.group(1))
            h = h.replace("</span><span", "</span>; <span").replace('<span class="row-links">', ": <span>").replace("</a><a", "</a>, <a")
            h = re.sub(r'href="(?!http|#|mailto)([^"#]+)', lambda k: f'href="{SITE}{k[1]}', h)
            return subprocess.run(["pandoc", "-f", "html", "-t", "markdown-raw_html-native_divs-native_spans-fenced_divs-bracketed_spans-link_attributes"],
                                  input=h, capture_output=True, text=True, check=True).stdout
        return re.sub(r"```\{=html\}\n(.*?)\n```", conv, body, flags=re.S)

    def add(self, kind, title, path, digest, match=None):
        ref = hashlib.sha256(path.read_bytes()).hexdigest()
        self.items.append({"kind": kind, "title": title, "folder": FOLDER[kind], "source_hash": digest,
                           "match": match or title, "base64Content": f"sha256:{ref}:{path}"})

    def build(self, kind, title, heading, body, mode="all", match=None):
        md = f"# {heading}\n\n{body}"
        safe = re.sub(r"[^\w -]", "", title)
        mdp, out = self.out / f"{safe}.md", self.out / f"{safe}.docx"
        mdp.write_text(md, encoding="utf-8")
        # Take each figure's alt text in document order, after the key/student split.
        base = ["pandoc", str(mdp), "-f", "markdown", "--lua-filter", str(HERE / "pages.lua"),
                "-M", f"split-mode={mode}"]
        if mode == "key":
            # the filter keeps only what follows the Answer Key heading, so add the title back
            tree = json.loads(subprocess.run(base + ["-t", "json"], capture_output=True, text=True, check=True).stdout)
            tree["blocks"].insert(0, {"t": "Header", "c": [1, ["", [], []], [{"t": "Str", "c": heading}]]})
        else:
            tree = json.loads(subprocess.run(base + ["-t", "json"], capture_output=True, text=True, check=True).stdout)
        alts, imgs = [], []

        def walk(x):
            if isinstance(x, dict):
                if x.get("t") == "Image":
                    kv = dict(x["c"][0][2])
                    alts.append(kv.get("alt") or text(x["c"][1]))
                    imgs.append(x["c"][2][0])
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)

        def text(x):
            if isinstance(x, dict):
                return x["c"] if x.get("t") == "Str" else " " if x.get("t") in ("Space", "SoftBreak") else text(x.get("c", []))
            return "".join(text(v) for v in x) if isinstance(x, list) else ""
        walk(tree["blocks"])
        run = subprocess.run(["pandoc", "-f", "json", "-o", str(out), f"--reference-doc={HERE/'reference.docx'}",
                              "--resource-path", str(self.src), "-M", "lang=en-US", "-M", f"title-meta={heading}"],
                             input=json.dumps(tree), capture_output=True, text=True, check=True)
        if run.stderr.strip():
            sys.exit(f"STOP: {title}: {run.stderr}")
        if any(not a.strip() for a in alts):
            print(f"WARNING: {title}: {sum(not a.strip() for a in alts)} figure(s) without alt text")
        ap = self.out / f"{safe}.alts.json"
        ap.write_text(json.dumps(alts))
        r = subprocess.run([sys.executable, str(HERE / "fixalt.py"), str(out), str(ap)], capture_output=True, text=True, check=True)
        if r.stdout.strip():
            sys.exit(f"STOP: {title}: {r.stdout}")
        h = hashlib.sha256(json.dumps(tree["blocks"]).encode())
        for i in imgs:
            p = self.src / i
            if p.exists():
                h.update(p.read_bytes())
        self.add(kind, title, out, h.hexdigest()[:32], match)

    def reading(self, slug):
        title, body = self.page(f"reading-{slug}.qmd")
        key = []

        def quiz(m):
            qs = json.loads(self.read(f"quizzes/{m[1]}.json"))["questions"]
            lines = []
            for i, q in enumerate(qs, 1):
                lines += [f"{i}. {q['q']}\n"] + [f"    {'ABCDEFG'[j]}.  {o}" for j, o in enumerate(q["options"])] + [""]
                a = q["answer"]
                key.append((m[1], f"{i}. {q['q']}\n\n    **Answer:** {'ABCDEFG'[a]}. {q['options'][a]}\n\n    {q.get('why', '')}\n"))
            before = body[:m.start()].rstrip().rsplit("\n", 1)[-1]
            return ("" if re.match(r"#+ .*Quiz", before) else "## Reading Quiz\n\n") + "\n".join(lines) + "\n"
        n = len(re.findall(r"reading-quiz ", body))
        body = re.sub(r'::: \{\.reading-quiz data-quiz="([\w-]+)"[^}]*\}\n+:::\n?', quiz, body)
        names = list(dict.fromkeys(k for k, _ in key))
        if len(names) != n:
            sys.exit(f"STOP: reading {slug}: found {len(names)} of {n} quizzes")
        self.build("reading", f"Reading - {title}", title, self.clean(body))
        if key:
            text = ""
            for i, nm in enumerate(names, 1):
                text += (f"## Quiz {i}\n\n" if len(names) > 1 else "") + "\n".join(t for k, t in key if k == nm) + "\n"
            self.build("quiz_key", f"Reading Quiz Answer Key - {title}", f"Reading Quiz Answer Key: {title}", text)

    def tutorial(self, name):
        title, body = self.page(f"{name}.qmd")
        body = self.clean(body)
        self.build("tutorial", f"Tutorial - {title}", title, body, "student")
        if "answer-key" in body:
            self.build("tutorial_key", f"Tutorial Answer Key - {title}", f"Answer Key: {title}", body, "key")
        else:
            print(f"WARNING: tutorial {name} has no answer key")

    def activity(self, row):
        _, body = self.page(f"{row['file']}.qmd")
        d = datetime.date.fromisoformat(row["date"])
        self.build("activity", f"{row['date']} {row['title']}", f"{d:%A, %B} {d.day}: {row['title']}",
                   self.clean(body), match=row["title"])

    def homework(self, name):
        title, body = self.page(f"{name}.qmd")
        self.build("homework", title, title, self.clean(body))

    def guide(self, title, md, extra=None):
        _, body = self.page(md)
        if extra and (self.src / extra).exists():
            body = (self.src / extra).read_text() + "\n\n" + body
        self.build("test", title, title, self.html_to_md(self.clean(body)))

    def test_doc(self, kind, title, stem):
        """Julia's Word test, unchanged except that "Case Study" reads "Test"."""
        src, out = TESTS / f"{stem}.docx", self.out / f"{title}.docx"
        seen = ""
        with zipfile.ZipFile(src) as zi, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
            for n in zi.namelist():
                b = zi.read(n)
                if n.endswith(".xml"):
                    s = b.decode("utf-8")
                    for a, r in (("Case Studies", "Tests"), ("case studies", "tests"), ("Case Study", "Test"),
                                 ("case study", "test"), ("Case study", "Test")):
                        s = s.replace(a, r)
                    if n.startswith(("word/", "docProps/")):
                        seen += html.unescape(re.sub(r"<[^>]+>", "", s))
                    b = s.encode("utf-8")
                zo.writestr(n, b)
        if re.search(r"case\s+stud", seen, re.I):
            sys.exit(f'STOP: {title} still says "case study"')
        self.add(kind, title, out, hashlib.sha256(src.read_bytes()).hexdigest()[:32])

    def day(self, date):
        rows = [r for r in self.rows("schedule") if r["date"] == date]
        rows = [r for r in rows if r["kind"] in ("concept", "prep", "case") and "no class" not in r["note"].lower()]
        for r in rows:
            for slug in dict.fromkeys(p.split("#")[0].strip() for p in r["readings"].split(";")
                                      if p.strip() and not re.match(r"\s*(link|text):", p)):
                # a part label may itself hold no ";", so every piece here should be a slug
                self.reading(slug)
            if r["tutorial"]:
                for t in r["tutorial"].split(";"):
                    self.tutorial(t.strip())
            for a in self.rows("activities"):
                if a["date"] == date:
                    self.activity(a)
            for n in re.findall(r"HW (\d+)", r["due"]):
                self.homework(f"homework_{n}")
            if "final project" in r["due"].lower():
                self.homework("final_project")
            if r["kind"] == "case":
                n = re.search(r"Test (\d)", r["topic"])[1]
                self.test_doc("test", f"Test {n}", f"case_study_{n}")
                self.test_doc("test_key", f"Test {n} Answer Key", f"case_study_{n}_answer_key")
                self.guide(f"Test {n} Study Guide", f"case_studies/cs{n}.md", f"_generated/case_{n}.md")
        return rows

    def final(self):
        self.test_doc("test", "Final Exam", "final_exam")
        self.test_doc("test_key", "Final Exam Answer Key", "final_exam_answer_key")
        self.guide("Final Exam Study Guide", "case_studies/final.md", "_generated/case_final.md")
        for rel, title in (("course_information.qmd", "Course Information"), ("command.qmd", "Command Compendium")):
            self.build("course", title, title, self.html_to_md(self.clean(self.page(rel)[1])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("date", nargs="?")
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--out", default="/home/user/drive_out")
    ap.add_argument("--final", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out) / (a.date or "final")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    src = out / "_src"
    git = ["git", "-C", str(REPO)]
    subprocess.run(git + ["worktree", "prune"], check=True)
    subprocess.run(git + ["worktree", "add", "-q", "--detach", str(src), a.ref], check=True)
    try:
        subprocess.run([sys.executable, "scripts/build_course.py"], cwd=src, check=True, stdout=subprocess.DEVNULL)
        x = Exporter(src, out)
        rows = [] if a.final else x.day(a.date)
        if a.final:
            x.final()
        elif not rows:
            print("No class that day: nothing to export.")
        diff = subprocess.run(git + ["diff", "--name-only", a.ref, "origin/draft", "--", *sorted(x.sources)],
                              capture_output=True, text=True, check=True).stdout.split() if x.sources else []
        if diff:
            print("NOTE: these pages have unpublished changes on draft:", ", ".join(diff))
        (out / "manifest.json").write_text(json.dumps(x.items, indent=1))
        for i in x.items:
            print(f"{i['kind']:13} {i['title']}")
    finally:
        subprocess.run(git + ["worktree", "remove", "--force", str(src)], check=False)


main()
