# Writes docx_build/<name>__<mode>.qmd copies with docx front matter.
import re, sys, pathlib
jobs = [l.split() for l in pathlib.Path("docx_export/tools/jobs.txt").read_text().splitlines() if l.strip()]
for name, mode in jobs:
    src = pathlib.Path(f"{name}.qmd").read_text()
    fm, body = re.match(r"---\n(.*?)\n---\n(.*)", src, re.S).groups()
    fm = "\n".join(l for l in fm.splitlines() if not l.startswith(("css:", "toc", "format:")))
    title = re.search(r'^title:\s*"?(.*?)"?\s*$', fm, re.M).group(1)
    if mode == "key":
        fm = re.sub(r'^title:.*$', f'title: "Answer Key: {title}"', fm, flags=re.M)
    head = fm + f"""
split-mode: {mode}
lang: en-US
format:
  docx:
    reference-doc: docx_export/tools/reference.docx
    toc: false
    fig-dpi: 150
filters:
  - docx_export/tools/split.lua
execute:
  warning: false
  message: false
"""
    pathlib.Path(f"{name}__{mode}.qmd").write_text(f"---\n{head}---\n{body}")
    print(f"{name}__{mode}.qmd")
