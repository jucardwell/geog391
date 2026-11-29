# Drive backup export (not part of the site)

Makes a Google Doc copy of every course item for Julia's Drive folder
Teaching > Spring_2027 > GEOG391 > course_materials (id 1MDK0GqfeN3vqcggTvka4j5ik1HU1BUT0).
Run it once, at the very end, after the materials stop changing. A rerun replaces the
earlier copies: trash the old docs in each subfolder, then upload the new ones.

## Drive folders
- readings 1Blur9kk9efc_zsFyGN4LuAEy4oEW-mDx: "Reading - <title>", quiz at the end
- course_information 1bWGdMM1ObTJBQaVUnSrqVMOyngSs9fAP: Course Information, Schedule, Command Compendium
- tutorials 18k_jwa9CVV9K3duBknxP2eYOsNi9MEZX: "Tutorial - <title>" (no answer key)
- homework 157j-DPok2gDbEa6Jaw7Bj8KkbpAXlMGQ: Homework 1-9, Final Project
- in_class_activities 15Ak2JdHrqyecrjnDWpT3jnxmck7j7rY-: "2027-MM-DD <name>", one per activity
- tests 1vyb4EJ9rDMNZ0fmeUbWJlA-hyAUsD5np: Test 1-4, Final Exam, and each study guide
- answer_keys 1A2fQLpM2Dvn4Ejvr-96DYBgyqojAuUhZ, with reading_quizzes 1nJ90Ti8QoW_UmLkJHOL7FOVzzMAgV87L,
  tests 1FIGPYyfD5sboHp0mBe7ILl670KP7Bzd4, tutorials 1OBsp6LeELgRmjg-Wp42N0dzFBSmzMWHm

## Steps
1. Readings (no R): `python3 reading2docx.py <slug> out` for every slug in course/readings.csv,
   then `python3 fixalt.py "out/Reading - <title>.docx" "out/<title>.alts.json"`.
2. Pages (no R): `python3 page2docx.py course_information.qmd "Course Information" out/x.docx`,
   same for schedule.qmd, and `case_studies/csN.md "Test N Study Guide" out/x.docx _generated/case_N.md`
   (run `python3 scripts/build_course.py` first so _generated exists).
3. Activities: `python3 act2docx.py` (splits activities.qmd at each ## heading).
4. Tests and their keys: the .docx files in the project folder geog391/case_studies/.
5. Tutorials, homework, final project, compendium need R: push a change under docx_export/tools/
   on a branch named in .github/workflows/docx-export.yml. GitHub renders jobs.txt
   (tutorials as student + key, the rest whole) with split.lua and commits the .docx files
   to docx_export/out/. Run fixalt.py on each before uploading.
6. Upload each .docx with Drive create_file (contentMimeType Word, base64Content as a
   sha256:<hash>:<path> file reference). Drive converts it to a Google Doc. File references
   only work for files under /home/user, not /mnt/project-files.

reference.docx is the Calibri reference doc with dark heading colors (contrast passes).
fixalt.py copies each figure's alt text into both places Word and Google read it.
