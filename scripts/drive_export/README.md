# Nightly Drive copies (not part of the site)

After each class day, copies that day's materials to Julia's Drive folder
Teaching > Spring_2027 > GEOG391 > course_materials as Google Docs. Lives only on branch
`claude/project-thread-sqo5b9`; never merge it into draft or main for this.

1. `git fetch origin main draft claude/project-thread-sqo5b9`, check out the branch, then
   `python3 scripts/drive_export/export_day.py YYYY-MM-DD` (reads `origin/main`, the live site).
   `--final` instead of a date: final exam, key, study guide, Course Information, Command Compendium.
   Needs pandoc and pyyaml. No R: tutorial output comes from `_freeze/`.
2. It prints STOP for anything it can't export cleanly, and NOTE when draft has newer versions.
3. For each item in `<out>/<date>/manifest.json`, list Google Docs in `folder` whose title is
   `match` (activities: ignore the date in front). If one carries appProperty `source_hash` equal
   to the item's, skip it. Otherwise create_file (contentMimeType Word, base64Content from the
   manifest, addAppProperties source_hash), confirm it exists, then trash the older copy.
   Never trash anything else: no slides, no PDFs, nothing Julia added.
4. Test files come from the project folder geog391/case_studies; "Case Study" becomes "Test".
