"""Does the kit help an agent? Same tasks and code, with the kit or with only Blood's stock notes.

Ignore `lint` for the `top` task: a public function that has tests but no caller is a lint warning.
--self-test grades the reference solutions (free). Otherwise this runs `claude -p` and spends usage:
  python scripts/eval_kit.py --model haiku --runs 3
"""
import argparse, json, pathlib, re, shutil, statistics as st, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
TASKS = sorted((ROOT / "kit/eval").glob("*.txt"))
SHELL = [f"Bash({c} *)" for c in ("blood", "cd", "echo", "cat", "head", "tail", "ls", "grep", "wc")]
SHELL += [f"PowerShell({c} *)" for c in ("blood", "Set-Location", "Select-Object", "Get-Content", "Write-Output")]
TOOLS = ",".join(["Read,Edit,Write,Glob,Grep", *SHELL])
# Without this, agents chain commands, get refused, and finish without ever compiling.
NOTE = "\n作業フォルダーはプロジェクトの最上位です。`blood check` などは、cd やパイプをつなげずに単独で実行してください。\n"
STOCK = """This is a Blood workspace (`workspace.blood` lists member packages).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).
"""


def sh(*cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf8")
    return r.returncode, r.stdout + r.stderr


def project(dest, arm):
    subprocess.run([sys.executable, str(ROOT / "kit/new.py"), str(dest)], check=True, capture_output=True)
    if arm == "stock":
        shutil.rmtree(dest / ".claude")
        (dest / "AGENTS.md").unlink()
        (dest / "CLAUDE.md").write_text(STOCK, encoding="utf8")


def grade(p, member, hidden):
    manifests = ("workspace.blood", "core/package.blood", "app/package.blood")
    same = all((p / m).read_text(encoding="utf8") == (ROOT / "kit/template" / m).read_text(encoding="utf8") for m in manifests)
    check, lint, test = (sh("blood", v, cwd=p)[0] == 0 for v in ("check", "lint", "test"))
    (p / member / "hidden_tests.blood").write_text(hidden, encoding="utf8", newline="\n")
    rc, out = sh("blood", "test", "-k", "hidden", cwd=p)
    return {"hidden": rc == 0, "check_and_test": check and test, "lint": lint, "caps_kept": same, "out": out[-1500:]}


def run(job):
    task, arm, i, a, base = job
    prompt, member, hidden, _, solution = re.split(r"--- (?:hidden|solution) (\w+)\n", task.read_text(encoding="utf8"))
    p = base / f"{task.stem}-{arm}-{i}"
    project(p, arm)
    if a.self_test:
        (p / member / "solution.blood").write_text(solution, encoding="utf8", newline="\n")
        info = {}
    else:
        cmd = ["claude", "-p", prompt + NOTE, "--model", a.model, "--output-format", "json", "--allowedTools", TOOLS, "--permission-mode", "dontAsk",
               "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence", "--max-budget-usd", str(a.budget)]
        try:
            r = subprocess.run(cmd, cwd=p, capture_output=True, text=True, encoding="utf8", timeout=600)
            d = json.loads(r.stdout)
            info = {"turns": d["num_turns"], "usd": d["total_cost_usd"], "seconds": d["duration_ms"] / 1000, "ended": d["subtype"],
                    "error": d["is_error"], "models": list(d["modelUsage"]), "denied": [str(x.get("tool_input", {}).get("command", x.get("tool_name")))[:200] for x in d["permission_denials"]], "answer": d.get("result", "")}
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:
            info = {"error": True, "ended": type(e).__name__}
    info["files"] = {f.relative_to(p).as_posix(): f.read_text(encoding="utf8") for m in ("core", "app") for f in (p / m).rglob("*.blood")}
    row = {"task": task.stem, "arm": arm, "run": i, **info, **grade(p, member, hidden)}
    print(json.dumps({k: v for k, v in row.items() if k not in ("out", "files", "answer")}, ensure_ascii=False), flush=True)
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--budget", type=float, default=0.3, help="USD limit per run")
    ap.add_argument("--task", help="run only this task")
    ap.add_argument("--out", type=pathlib.Path, help="write all rows here as JSON")
    a = ap.parse_args()
    arms, runs = (("kit",), 1) if a.self_test else (("stock", "kit"), a.runs)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d, ThreadPoolExecutor(6) as pool:
        jobs = [(t, arm, i, a, pathlib.Path(d)) for i in range(runs) for t in TASKS if a.task in (None, t.stem) for arm in arms]
        rows = list(pool.map(run, jobs))
    if a.out:
        a.out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf8", newline="\n")
    if not a.self_test:
        for arm in arms:
            xs = [r for r in rows if r["arm"] == arm]
            mid = lambda k: st.median([r[k] for r in xs if k in r] or [0])
            print(f"{arm}: hidden {sum(r['hidden'] for r in xs)}/{len(xs)}, check+test {sum(r['check_and_test'] for r in xs)}/{len(xs)}, lint {sum(r['lint'] for r in xs)}/{len(xs)}, "
                  f"runs with a refused blood command {sum(any('blood' in c for c in r.get('denied', [])) for r in xs)}, "
                  f"median turns {mid('turns'):.0f}, usd {mid('usd'):.3f}, seconds {mid('seconds'):.0f}")
    sys.exit(a.self_test and not all(r["hidden"] and r["caps_kept"] for r in rows))


main()
