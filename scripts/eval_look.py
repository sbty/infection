"""What does it cost an agent to check frames by eye, and with `look` pointing at the changes?

48 frames of a small game before and after a change, with four seeded defects per case. Needs Pillow and numpy.
  python scripts/eval_look.py --self-test   # `look` must find every seeded defect and nothing else (free)
  python scripts/eval_look.py --runs 5      # runs `claude -p`, spends usage
"""
import argparse, json, os, pathlib, re, statistics as st, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXE = ROOT / "out" / "tools" / "look.exe"
W, H, N = 480, 270, 48
# (object, kind, first frame, last frame)
CASES = {
    "a": [("enemy", "missing", 20, 26), ("score", "text", 0, 47), ("coin2", "color", 33, 33), ("door", "moved", 10, 40)],
    "b": [("hero", "moved", 15, 18), ("lives", "text", 30, 47), ("other", "extra", 5, 6), ("flag", "color", 22, 30)],
    "c": [("cloud", "missing", 40, 44), ("coin1", "moved", 0, 47), ("hero", "color", 12, 13), ("other", "extra", 28, 35)],
    # Written after `look` was changed because of a, b and c, so nothing was tuned on these.
    "d": [("coin3", "moved", 8, 19), ("coin1", "color", 44, 45), ("lives", "text", 0, 12), ("enemy", "missing", 30, 31)],
    "e": [("door", "moved", 25, 47), ("score", "text", 17, 17), ("hero", "color", 36, 40), ("coin2", "moved", 3, 9)],
    "f": [("cloud", "missing", 22, 22), ("coin3", "color", 11, 13), ("flag", "color", 0, 47), ("other", "extra", 40, 43)],
    # Written after the second change, which d and e led to. The published comparison uses these.
    "g": [("coin2", "moved", 21, 27), ("coin3", "color", 5, 5), ("lives", "text", 38, 41), ("cloud", "missing", 14, 15)],
    "h": [("coin3", "moved", 0, 6), ("score", "text", 24, 47), ("flag", "color", 10, 10), ("enemy", "missing", 43, 46)],
    "i": [("coin1", "moved", 31, 33), ("coin2", "color", 12, 20), ("door", "moved", 6, 8), ("other", "extra", 44, 44)],
}
ASK = """横スクロールゲームの同じ場面を、変更の前と後で 48 コマずつ描画しました。コマ番号は 0 から 47 です。
変更後に混入した見た目の不具合をすべて見つけてください。見えないほどわずかな画質の揺れは不具合ではありません。

画面にあるもの: hero（青い四角、左右に動く）、enemy（赤い三角）、coin1・coin2・coin3（黄色い丸、左から順）、cloud（白い雲）、door（緑の長方形）、flag（紫の旗）、score（左上の文字）、lives（右上の文字）。これ以外は other。
種類: missing（消えた）、moved（位置がずれた）、color（色が違う）、text（文字が違う）、extra（余計な物がある）。

最後に、見つけた不具合を次の形の JSON 配列だけを含む ```json ブロックで答えてください。from と to は、不具合が見える最初と最後のコマ番号です。
[{"object": "...", "kind": "...", "from": 0, "to": 0}]

"""


def draw(i, bugs):
    on = {o: k for o, k, a, b in bugs if a <= i <= b}
    im = Image.new("RGB", (W, H), (120, 180, 235))
    d = ImageDraw.Draw(im)
    big = ImageFont.load_default(20)
    d.rectangle((0, 220, W, H), fill=(110, 80, 50))

    def at(name, x, y, dx=6, dy=0):
        return (x + dx, y + dy) if on.get(name) == "moved" else (x, y)

    def fill(name, normal, wrong):
        return wrong if on.get(name) == "color" else normal

    if on.get("cloud") != "missing":
        for dx, r in ((0, 14), (18, 18), (38, 13)):
            d.ellipse((200 + dx - r, 60 - r, 200 + dx + r, 60 + r), fill=(250, 250, 250))
    x, y = at("door", 430, 165)
    d.rectangle((x, y, x + 26, 219), fill=(40, 130, 60))
    d.rectangle((365, 150, 368, 219), fill=(60, 60, 60))
    d.rectangle((369, 150, 395, 166), fill=fill("flag", (130, 60, 170), (170, 60, 130)))
    for n, cx in enumerate((90, 180, 270), 1):
        x, y = at(f"coin{n}", cx, 120, 5, 0)
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=fill(f"coin{n}", (245, 205, 40), (225, 150, 40)))
    if on.get("enemy") != "missing":
        x = 300 + i % 8
        d.polygon(((x, 219), (x + 24, 219), (x + 12, 195)), fill=(205, 40, 40))
    x, y = at("hero", 30 + i * 4, 196, 0, -6)
    d.rectangle((x, y, x + 22, y + 22), fill=fill("hero", (40, 70, 200), (70, 40, 200)))
    if on.get("other") == "extra":
        d.rectangle((410, 90, 420, 100), fill=(20, 20, 20))
    d.text((10, 8), "SCORE 1270" if on.get("score") else "SCORE 1210", font=big, fill=(20, 20, 20))
    d.text((390, 8), "LIVES 8" if on.get("lives") else "LIVES 3", font=big, fill=(20, 20, 20))
    return np.asarray(im)


def frames(case):
    """Before is clean. After has the defects plus a small wobble in every pixel, as a new renderer or codec would add."""
    rng = np.random.default_rng(7)
    before = [draw(i, []) for i in range(N)]
    after = [np.clip(draw(i, CASES[case]).astype(int) + rng.integers(-2, 3, (H, W, 3)), 0, 255).astype(np.uint8) for i in range(N)]
    return before, after


def write(d, case, arm):
    before, after = frames(case)
    if arm != "sheets":
        for name, fs in (("before", before), ("after", after)):
            (d / name).mkdir()
            for i, f in enumerate(fs):
                Image.fromarray(f).save(d / name / f"{i:02}.png")
        return
    font = ImageFont.load_default(20)
    for s in range(0, N, 4):
        sheet = Image.new("RGB", (W * 4 + 24, H * 2 + 60), (255, 255, 255))
        t = ImageDraw.Draw(sheet)
        for c in range(4):
            for row, fs in enumerate((before, after)):
                x, y = c * (W + 8), row * (H + 30)
                t.text((x, y + 2), f"{'before' if row == 0 else 'after'} {s + c}", font=font, fill=(0, 0, 0))
                sheet.paste(Image.fromarray(fs[s + c]), (x, y + 28))
        sheet.save(d / f"sheet-{s:02}-{s + 3:02}.png")


HOW = {
    "frames": "before/00.png から before/47.png が変更前、after/ の同じ名前が変更後です。Read で画像を見て確かめてください。",
    "sheets": "sheet-00-03.png のように 4 コマずつまとめた画像が 12 枚あります（上が変更前、下が変更後、番号つき）。Read で見て確かめてください。",
    "look": "before/ が変更前、after/ が変更後です。まず `look before after` を単独で実行すると、変化した区間、場所と、証拠の画像（上段は左から変更前、変更後、変わった画素。下段は画面全体で、場所を枠で示す）が得られます。画像は Read で見られます。使い方は `look --help` にあります。",
}


def score(case, answer):
    blocks = re.findall(r"```json\s*(.*?)```", answer, re.S)
    try:
        got = [(g["object"], g["kind"], int(g["from"]), int(g["to"])) for g in json.loads(blocks[-1])]
    except (IndexError, ValueError, KeyError, TypeError):
        got = []
    want = CASES[case]
    pairs = {w[:2] for w in want}
    return {"found": len(pairs & {g[:2] for g in got}), "exact": len(set(want) & set(got)), "false": sum(g[:2] not in pairs for g in got), "got": got}


def run(job):
    case, arm, i, a, base = job
    d = base / f"{case}-{arm}-{i}"
    d.mkdir()
    write(d, case, arm)
    shell = arm == "look"
    cmd = ["claude", "-p", "--model", a.model, "--output-format", "json", "--permission-mode", "dontAsk", "--setting-sources", "project", "--strict-mcp-config",
           "--no-session-persistence", "--max-budget-usd", "0.5", "--tools", "Read,Bash" if shell else "Read", "--allowedTools", ",".join(["Read", *(f"Bash({c} *)" for c in ("look", "cd", "ls", "echo", "head", "cat", "wc"))]) if shell else "Read"]
    env = {**os.environ, "PATH": f"{EXE.parent}{os.pathsep}{os.environ['PATH']}"}
    row = {"case": case, "arm": arm, "run": i}
    try:
        r = subprocess.run(cmd, input=ASK + HOW[arm], cwd=d, env=env, capture_output=True, text=True, encoding="utf8", timeout=400)
        o = json.loads(r.stdout)
        u = o["usage"]
        row |= {"error": o["is_error"], "ended": o["subtype"], "turns": o["num_turns"], "usd": o["total_cost_usd"], "seconds": o["duration_ms"] / 1000,
                "tokens_in": u["input_tokens"] + u["cache_read_input_tokens"] + u["cache_creation_input_tokens"], "tokens_out": u["output_tokens"],
                "models": list(o["modelUsage"]), "denied": [json.dumps(x["tool_input"], ensure_ascii=False)[:200] for x in o["permission_denials"]], "answer": o.get("result", "")}
    except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        row |= {"error": True, "ended": type(e).__name__}
    row |= score(case, row.get("answer", ""))
    print(json.dumps({k: v for k, v in row.items() if k != "answer"}, ensure_ascii=False), flush=True)
    return row


def self_test(base):
    bad = 0
    for case, want in CASES.items():
        d = base / case
        d.mkdir()
        write(d, case, "look")
        t = time.perf_counter()
        r = subprocess.run([str(EXE), "before", "after"], cwd=d, capture_output=True, text=True, encoding="utf8")
        t = time.perf_counter() - t
        lines = [json.loads(x) for x in r.stdout.splitlines()]
        same = subprocess.run([str(EXE), "before", "before"], cwd=d, capture_output=True).returncode
        ok = r.returncode == 1 and same == 0 and sorted((x["from"], x["to"]) for x in lines) == sorted(w[2:] for w in want)
        bad += not ok
        print("ok  " if ok else "FAIL", case, f"{len(lines)} changes in {t:.2f} s", "" if ok else r.stdout + r.stderr)
    return bad > 0


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--self-test", action="store_true")
ap.add_argument("--model", default="haiku")
ap.add_argument("--runs", type=int, default=5)
ap.add_argument("--cases", default="ghi", help="which cases to run, e.g. ghi or a")
ap.add_argument("--arm", choices=HOW)
ap.add_argument("--dump", type=pathlib.Path, help="write one case's frames and sheets here and stop")
ap.add_argument("--out", type=pathlib.Path)
a = ap.parse_args()
if a.dump:
    for arm in ("look", "sheets"):
        a.dump.mkdir(parents=True, exist_ok=True)
        write(a.dump, a.cases[0], arm)
    sys.exit()
EXE.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["blood", "build", "--release", "-o", str(EXE)], cwd=ROOT / "look", check=True, capture_output=True)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    base = pathlib.Path(t)
    if a.self_test:
        sys.exit(self_test(base))
    jobs = [(c, arm, i, a, base) for i in range(a.runs) for c in a.cases for arm in HOW if a.arm in (None, arm)]
    with ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(run, jobs))
if a.out:
    a.out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf8", newline="\n")
for arm in HOW:
    xs = [r for r in rows if r["arm"] == arm]
    if xs:
        print(f"{arm}: found {sum(r['found'] for r in xs)}/{len(xs) * 4}, exact {sum(r['exact'] for r in xs)}, false {sum(r['false'] for r in xs)}",
              {k: round(st.median([r[k] for r in xs if k in r] or [0]), 4) for k in ("turns", "seconds", "usd", "tokens_in")})
