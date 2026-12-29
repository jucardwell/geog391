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
