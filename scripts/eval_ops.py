"""What does it cost an agent to do office work through a web page, and through a CLI?

Both sides run the same Blood program on the same data; only the way in differs.
  python scripts/eval_ops.py --self-test                      # checks the grader and the page's server (free)
  python scripts/eval_ops.py --pw DIR/node_modules --runs 5   # runs `claude -p`, spends usage
DIR is where you ran `npm install @playwright/mcp@0.0.88`. The browser is the installed Edge.
"""
import argparse, json, os, pathlib, random, statistics as st, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXE = ROOT / "out" / "tools" / "expense.exe"
PAGE_TOOLS = ["navigate", "snapshot", "click", "type", "fill_form", "select_option", "press_key", "find", "wait_for", "take_screenshot"]
# Left out so that the page side has to use the page.
HIDDEN_TOOLS = ["evaluate", "run_code_unsafe", "network_request", "network_requests", "console_messages", "file_upload", "drop"]


def data():
    r = random.Random(26)
    return [{"id": i, "who": r.choice(["sato", "ito", "mori", "abe"]), "category": r.choice(["taxi", "meal", "hotel", "book"]),
             "yen": r.randrange(5, 300) * 100, "receipt": r.random() < 0.7,
             "status": r.choices(["Pending", "Approved", "Rejected"], [6, 2, 1])[0], "reason": ""} for i in range(1, 41)]


# name: (request, for each pending expense: None, "Approved" or the reason to reject it)
TASKS = {
    "approve": ("未処理の taxi のうち、領収書があるものをすべて承認してください。",
                lambda e: "Approved" if e["category"] == "taxi" and e["receipt"] else None),
    "reject": ("未処理で領収書がなく、金額が 10000 円以上のものを、理由「no receipt」ですべて却下してください。",
               lambda e: "no receipt" if not e["receipt"] and e["yen"] >= 10000 else None),
    "person": ("申請者が ito の未処理をすべて片付けてください。領収書があり 15000 円以下なら承認、それ以外は理由「needs review」で却下します。",
               lambda e: None if e["who"] != "ito" else "Approved" if e["receipt"] and e["yen"] <= 15000 else "needs review"),
    "mixed": ("未処理のうち、meal で 5000 円以下のものは承認し、hotel で 20000 円を超えるものは理由「too high」で却下してください。ほかは変更しないでください。",
              lambda e: "Approved" if e["category"] == "meal" and e["yen"] <= 5000 else "too high" if e["category"] == "hotel" and e["yen"] > 20000 else None),
}


def expected(rule):
    out = data()
    for e in out:
        what = rule(e) if e["status"] == "Pending" else None
        if what:
            e.update(status="Approved") if what == "Approved" else e.update(status="Rejected", reason=what)
    return out


def serve(d):
    p = subprocess.Popen([sys.executable, str(ROOT / "expense/gui.py"), str(EXE), str(d)], stdout=subprocess.PIPE, text=True)
    return p, p.stdout.readline().strip()


def run(job):
    task, arm, i, a, base = job
    d, work = base / f"{task}-{arm}-{i}", base / f"{task}-{arm}-{i}-cwd"
    d.mkdir(), work.mkdir()
    (d / "expenses.json").write_text(json.dumps(data()), encoding="utf8")
    server = None
    prompt = TASKS[task][0] + "\n"
    cmd = ["claude", "-p", "--model", a.model, "--output-format", "json", "--permission-mode", "dontAsk", "--setting-sources", "project",
           "--strict-mcp-config", "--no-session-persistence", "--max-budget-usd", "0.5"]
    if arm == "cli":
        work = d
        prompt += "`expense` コマンドで操作します。使い方は `expense --help` で確かめ、cd やパイプをつなげずに単独で実行してください。"
        cmd += ["--tools", "Bash", "--allowedTools", "Bash(expense *)"]
    else:
        server, url = serve(d)
        prompt += f"ブラウザーで {url} を開いて操作します。"
        mcp = {"mcpServers": {"pw": {"command": "node", "args": [str(a.pw / "@playwright/mcp/cli.js"), "--browser", "msedge", "--headless", "--isolated"]}}}
        cmd += ["--mcp-config", json.dumps(mcp), "--tools", "", "--allowedTools", ",".join(f"mcp__pw__browser_{t}" for t in PAGE_TOOLS),
                "--disallowedTools", ",".join(f"mcp__pw__browser_{t}" for t in HIDDEN_TOOLS)]
    env = {**os.environ, "PATH": f"{EXE.parent}{os.pathsep}{os.environ['PATH']}"}
    try:
        r = subprocess.run(cmd, input=prompt, cwd=work, env=env, capture_output=True, text=True, encoding="utf8", timeout=400)
        o = json.loads(r.stdout)
        u = o["usage"]
        info = {"error": o["is_error"], "ended": o["subtype"], "turns": o["num_turns"], "usd": o["total_cost_usd"], "seconds": o["duration_ms"] / 1000,
                "tokens_in": u["input_tokens"] + u["cache_read_input_tokens"] + u["cache_creation_input_tokens"], "tokens_out": u["output_tokens"],
                "models": list(o["modelUsage"]), "denied": [f"{x['tool_name']} {json.dumps(x['tool_input'], ensure_ascii=False)}"[:200] for x in o["permission_denials"]],
                "answer": o.get("result", "")}
    except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        info = {"error": True, "ended": type(e).__name__}
    finally:
        if server:
            server.kill()
    got, before, want = json.loads((d / "expenses.json").read_text(encoding="utf8")), data(), expected(TASKS[task][1])
    row = {"task": task, "arm": arm, "run": i, **info, "correct": got == want,
           "missed": sum(g == b != w for g, b, w in zip(got, before, want)), "wrong": sum(g != b and g != w for g, b, w in zip(got, before, want))}
    print(json.dumps({k: v for k, v in row.items() if k != "answer"}, ensure_ascii=False), flush=True)
    return row


def self_test(base):
    """The CLI and the page's server must both reach every expected end state."""
    import urllib.request
    for name, (_, rule) in TASKS.items():
        want = expected(rule)
        groups = {}
        for b, w in zip(data(), want):
            if b != w:
                groups.setdefault((w["status"], w["reason"]), []).append(str(w["id"]))
        assert groups, name
        calls = [["approve", *ids] if s == "Approved" else ["reject", *ids, "--reason", why] for (s, why), ids in groups.items()]
        for way in ("cli", "gui"):
            d = base / f"{name}-{way}"
            d.mkdir()
            (d / "expenses.json").write_text(json.dumps(data()), encoding="utf8")
            if way == "cli":
                for c in calls:
                    subprocess.run([str(EXE), *c], cwd=d, check=True, capture_output=True)
            else:
                p, url = serve(d)
                try:
                    for c in calls:
                        req = urllib.request.Request(url + "run", json.dumps(c).encode(), {"Origin": url[:-1]})
                        assert "rows" in json.load(urllib.request.urlopen(req))
                finally:
                    p.kill()
            assert json.loads((d / "expenses.json").read_text(encoding="utf8")) == want, (name, way)
        print(f"ok {name}: {sum(map(len, groups.values()))} of 40 expenses change")


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--self-test", action="store_true")
ap.add_argument("--pw", type=pathlib.Path, help="node_modules that holds @playwright/mcp")
ap.add_argument("--model", default="haiku")
ap.add_argument("--runs", type=int, default=5)
ap.add_argument("--task", choices=TASKS)
ap.add_argument("--out", type=pathlib.Path)
a = ap.parse_args()
if not a.self_test and not a.pw:
    ap.error("--pw is required")
EXE.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["blood", "build", "--release", "-o", str(EXE)], cwd=ROOT / "expense", check=True, capture_output=True)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    base = pathlib.Path(t)
    if a.self_test:
        sys.exit(self_test(base))
    jobs = [(t, arm, i, a, base) for i in range(a.runs) for t in TASKS if a.task in (None, t) for arm in ("gui", "cli")]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(run, jobs))
if a.out:
    a.out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf8", newline="\n")
for arm in ("gui", "cli"):
    xs = [r for r in rows if r["arm"] == arm]
    print(f"{arm}: correct {sum(r['correct'] for r in xs)}/{len(xs)}", {k: round(st.median([r[k] for r in xs if k in r] or [0]), 3) for k in ("turns", "seconds", "usd", "tokens_in", "tokens_out")})
