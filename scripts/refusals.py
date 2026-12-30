"""Check every refusals/*.txt case: `bad` must be refused with the expected code, `good` must pass.

--record rewrites the `expect:` lines and wiki/diagnostics.md from what this compiler reports.
"""
import json, pathlib, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent


def check(code):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        p = pathlib.Path(d)
        (p / "package.blood").write_text('Package { name: "case" }\n', encoding="utf8")
        (p / "main.blood").write_text("namespace case\n" + code, encoding="utf8", newline="\n")
        r = subprocess.run(["blood", "--json", "check"], cwd=p, capture_output=True, text=True, encoding="utf8")
        return r.returncode, r.stdout + r.stderr


def run(path):
    text = path.read_text(encoding="utf8")
    head, bad, good = re.split(r"--- bad\n|--- good\n", text)
    (bad_rc, bad_out), (good_rc, good_out) = check(bad), check(good)
    codes = re.findall(r"rejected (\w+):", bad_out)
    return path, text, head, (bad_rc, codes, bad_out), (good_rc, good_out)


def page(rows):
    version = re.search(r'toolchain: "(.+?)"', (ROOT / "package.blood").read_text(encoding="utf8"))[1]
    out = [f"---\nblood: {version}\nverified: {time.strftime('%Y-%m-%d')}\n---\n", "# 診断コードと直し方\n",
           "`python scripts/refusals.py --record` が `refusals/*.txt` から生成する。手で編集しない。",
           "各ケースの「誤」は実際に拒否され、「正」は `blood check` を通ることを確認済み。",
           "`accepted` は、公式 skill が避けるよう書いているがコンパイラは受理する、という意味。\n"]
    for name, title, code, message, bad, good in rows:
        out += [f"## `{code}`: {title}\n", f"ケース: `refusals/{name}.txt`\n"]
        out += [f"> {message}\n"] if message else []
        out += [f"誤:\n\n```text\n{bad.strip()}\n```\n", f"正:\n\n```text\n{good.strip()}\n```\n"]
    (ROOT / "wiki/diagnostics.md").write_text("\n".join(out), encoding="utf8", newline="\n")


def main():
    failed, rows = 0, []
    with ThreadPoolExecutor(4) as pool:
        for path, text, head, bad, good in pool.map(run, sorted((ROOT / "refusals").glob("*.txt"))):
            got = bad[1][0] if bad[0] and bad[1] else "accepted" if not bad[0] else "no_code"
            if "--record" in sys.argv:
                path.write_text(re.sub(r"expect: .*", f"expect: {got}", text, count=1), encoding="utf8", newline="\n")
                head = f"expect: {got}"
            message = None
            if bad[1]:
                first = json.loads(bad[2].splitlines()[0])["diagnostics"][0]
                message = re.search(r"rejected \w+: (.*?)(?: \([^()]*\))? at main\.blood", first)[1]
                hint = re.search(r"hint: (.*)", first)
                message += f"（hint: {hint[1]}）" if hint else ""
            _, bad_src, good_src = re.split(r"--- bad\n|--- good\n", text)
            rows.append((path.stem, re.search("title: (.*)", text)[1], got, message, bad_src, good_src))
            want = re.search(r"expect: (\S+)", head)[1]
            ok = got == want and good[0] == 0
            failed += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {path.stem}: {got}")
            if "-v" in sys.argv or not ok:
                print("   bad :", bad[2].strip()[:700])
                if good[0]:
                    print("   good:", good[1].strip()[:700])
    if "--record" in sys.argv:
        page(rows)
    sys.exit(1 if failed else 0)


main()
