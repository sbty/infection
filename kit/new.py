"""Create a Blood project wired for AI coding: python kit/new.py PATH"""
import pathlib, shutil, sys

KIT = pathlib.Path(__file__).resolve().parent

if len(sys.argv) != 2:
    sys.exit(__doc__)
dest = pathlib.Path(sys.argv[1])
if dest.exists():
    sys.exit(f"{dest} already exists")
shutil.copytree(KIT / "template", dest, ignore=shutil.ignore_patterns(".blood"))
shutil.copytree(KIT.parent / "skills/blood-handson", dest / ".claude/skills/blood-handson")
print(f"created {dest}\nnext: cd {dest} && blood test && blood run app.main -- AGENTS.md")
