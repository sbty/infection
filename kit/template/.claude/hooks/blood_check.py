"""PostToolUse hook: run `blood check` after a Blood file is edited and hand any refusal to Claude."""
import json, pathlib, shutil, subprocess, sys

MAX_CHARS = 4000

sys.stderr.reconfigure(encoding="utf8")
edited = pathlib.Path(json.load(sys.stdin.buffer).get("tool_input", {}).get("file_path", ""))
if edited.suffix != ".blood":
    sys.exit(0)
if not shutil.which("blood"):
    sys.exit("blood is not on PATH, so the edit was not checked")

# The workspace root if there is one, else the nearest package.
parents = edited.resolve().parents
root = next((p for name in ("workspace.blood", "package.blood") for p in parents if (p / name).exists()), None)
if not root:
    sys.exit(0)

r = subprocess.run(["blood", "check"], cwd=root, capture_output=True, text=True, encoding="utf8")
if r.returncode:
    print(f"blood check refused this edit:\n{(r.stdout + r.stderr).strip()[:MAX_CHARS]}", file=sys.stderr)
    sys.exit(2)  # exit 2 is what makes Claude see stderr
