"""Keep columns and indents lined up now that code is set in Calibri.

Every letter in Calibri has its own width, so R's printed tables (which rely on
equal-width letters) would drift out of line. This runs after Quarto renders,
before the answer keys are locked, and
  - puts each cell of a printed table in a box as wide as its original columns
  - widens the spaces that indent a line of code
The text itself does not change, so copying it still gives the original.
"""
import os
import pathlib
import re

from bs4 import BeautifulSoup, NavigableString

SITE = pathlib.Path(os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", "_site"))
if not SITE.is_absolute():
    SITE = pathlib.Path(__file__).resolve().parent.parent / SITE

COLUMN = 0.56  # width of one column, in em; a Calibri digit is 0.507em
INNER_GAP = re.compile(r"\S {2,}\S")
NUMBER = re.compile(r"^[-+<]?[\d.][\d.,e+-]*[.,]?$|^-?Inf$|^NA$")

# Lines that are not table rows, such as "Multiple R-squared:  0.637", "t = 20.389, df = 2670"
# and "95 percent confidence interval:"
LABEL = re.compile(r"^\s*[A-Za-z][^:]*[\w)]: | = |[a-z]:\s*$| links\s*$")
# Column headings R writes as two words
HEADINGS = {("Std.", "Error"), ("t", "value"), ("z", "value"), ("F", "value"),
            ("1st", "Qu."), ("3rd", "Qu."), ("Sum", "Sq"), ("Mean", "Sq"),
            ("low", "income"), ("not", "low"), ("Not", "significant"),
            ("Cold", "spot"), ("Hot", "spot"), ("mean", "in"), ("in", "group"), ("group", "rural"),
            ("group", "non-rural"), ("group", "urban"), ("Moran", "I"), ("I", "statistic")}
# One entry of summary() for a data frame, such as "1st Qu.: 51378"
SUMMARY = re.compile(r"(Min\.|1st Qu\.|Median|Mean|3rd Qu\.|Max\.) *(: *-?[\d.]+)")


def tables(lines: list[str]) -> list[list[int]]:
    """Line numbers of each printed table.

    Tables are separated by blank lines. R also splits a wide table into parts
    stacked on each other, so a new heading line starts a new table.
    """
    found, block = [], []
    has_numbers = False
    for i, line in enumerate(lines + [""]):
        numbers = any(NUMBER.match(word) for word in line.split()[1:])
        heading = (has_numbers and line.startswith("  ")
                   and not any(NUMBER.match(word) for word in line.split()))
        if line.strip() and not heading:
            block.append(i)
            has_numbers = has_numbers or numbers
            continue
        if any(INNER_GAP.search(lines[j]) and not LABEL.search(lines[j]) for j in block):
            found.append([j for j in block
                          if not LABEL.search(lines[j])
                          and (INNER_GAP.search(lines[j]) or re.match(r"[ \d\[]", lines[j])
                               or sum(bool(NUMBER.match(w)) for w in lines[j].split()) > 1)])
        block, has_numbers = [i] if heading else [], False
    return found


def cells(line: str, gaps: set[int]) -> list[tuple[int, int]]:
    """Start and end of each cell. Words such as "Std. Error" stay in one cell."""
    words = list(re.finditer(r"\S+", line))
    text = [m.group() for m in words]
    out = []
    for n, m in enumerate(words):
        if n and m.start() == out[-1][1] + 1:
            start, end = out[-1]
            before = line[start:end]
            if (text[n - 1], text[n]) in HEADINGS or before.count("(") > before.count(")"):
                join = True
            elif tuple(text[n:n + 2]) in HEADINGS or tuple(text[max(n - 2, 0):n]) in HEADINGS \
                    or text[n].startswith("Pr("):
                join = False
            else:
                join = end not in gaps and (
                    before == "<" or not (NUMBER.match(before) or NUMBER.match(text[n])))
            if join:
                out[-1] = (start, m.end())
                continue
        out.append(m.span())
    return out


def box(soup, text: str, columns: int, left: bool = False):
    span = soup.new_tag("span", attrs={"class": "col-l" if left else "col-r",
                                       "style": f"width:{columns * COLUMN:.2f}em"})
    span.string = text
    return span


def align_table(soup, pre) -> bool:
    lines = pre.get_text().split("\n")
    # For each table line: where each piece (cell or run of spaces) ends, and its side.
    plan = {}
    for rows in tables(lines):
        width = max(len(lines[i]) for i in rows)
        gaps = {c for c in range(width) if all(lines[i][c:c + 1] in ("", " ") for i in rows)}
        summary = {i: [m.span(g) for m in SUMMARY.finditer(lines[i]) for g in (1, 2)] for i in rows}
        found = {i: summary[i] or cells(lines[i], gaps) for i in rows}
        starts = [a for spans in found.values() for a, _ in spans]
        ends = [b for spans in found.values() for _, b in spans]
        for i, spans in found.items():
            pieces, at = [], 0
            for n, (a, b) in enumerate(spans):
                left = starts.count(a) > ends.count(b) or (
                    n == 0 and a < 4 and not NUMBER.match(lines[i][a:b]))
                if summary[i]:
                    left = n % 2 == 0
                if a > at:
                    pieces.append((at, a, True))
                pieces.append((a, b, left))
                at = b
            if at < len(lines[i]):
                pieces.append((at, len(lines[i]), True))
            plan[i] = pieces
    if not plan:
        return False

    line = col = 0
    for node in list(pre.find_all(string=True)):
        out = []
        for k, part in enumerate(str(node).split("\n")):
            if k:
                out.append(NavigableString("\n"))
                line, col = line + 1, 0
            if line not in plan:
                # Not a table row: only the indent needs its original width.
                indent = 0 if col else len(part) - len(part.lstrip(" "))
                if indent:
                    out.append(box(soup, part[:indent], indent, True))
                if part[indent:]:
                    out.append(NavigableString(part[indent:]))
            else:
                for a, b, left in plan[line]:
                    a, b = max(a, col), min(b, col + len(part))
                    if a < b:
                        out.append(box(soup, part[a - col:b - col], b - a, left))
            col += len(part)
        if out:
            node.replace_with(*out)
    return True


def widen_indents(soup, pre) -> bool:
    changed, at_line_start = False, True
    for node in list(pre.find_all(string=True)):
        out = []
        for k, part in enumerate(str(node).split("\n")):
            if k:
                out.append(NavigableString("\n"))
                at_line_start = True
            indent = len(part) - len(part.lstrip(" ")) if at_line_start else 0
            if indent:
                out.append(box(soup, part[:indent], indent, True))
                changed = True
            if part[indent:]:
                out.append(NavigableString(part[indent:]))
            if part:
                at_line_start = part.strip() == ""
        if any(not isinstance(piece, NavigableString) for piece in out):
            node.replace_with(*out)
    return changed


def main() -> None:
    count = 0
    for path in sorted(SITE.glob("*.html")):
        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        changed = False
        for pre in soup.find_all("pre"):
            if "ai-template" in pre.get("class", []) or pre.find_parent(class_="ai-template"):
                continue
            is_code = "r" in pre.get("class", [])
            before = pre.get_text()
            done = widen_indents(soup, pre) if is_code else align_table(soup, pre)
            if pre.get_text() != before:
                raise SystemExit(f"calibri_columns: text changed in {path.name}")
            changed |= done
            count += done
        if changed:
            path.write_text(str(soup), encoding="utf-8")
    print(f"calibri_columns: lined up {count} code and output blocks")


if __name__ == "__main__":
    main()
