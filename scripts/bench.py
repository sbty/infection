"""Build both benchmark programs, run them interleaved, time the toolchain, write results/<version>/.

Run it alone: anything else on the machine distorts the numbers. Takes about a minute.
"""
import json, os, pathlib, platform, re, shutil, statistics as st, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
EXE = ".exe" if os.name == "nt" else ""
ROUNDS = 5
RUST_FLAGS = ["-O", "-C", "overflow-checks=yes", "-C", "target-cpu=x86-64-v3"]


def sh(*cmd, cwd=ROOT):
    start = time.perf_counter()
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding="utf8")
    took = time.perf_counter() - start
    if r.returncode:
        sys.exit(f"{cmd} failed\n{r.stdout}{r.stderr}")
    return r.stdout, took


def cpu():
    if os.name == "nt":
        return sh("powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name")[0].strip()
    return platform.processor() or platform.machine()


def runtime():
    bins = {"blood": OUT / f"bench_blood{EXE}", "rust": OUT / f"bench_rust{EXE}"}
    with ThreadPoolExecutor() as pool:  # builds are not timed, so they may overlap
        list(pool.map(lambda c: sh(*c), [
            ("blood", "build", "infection.bench.main", "-o", bins["blood"]),
            ("rustc", *RUST_FLAGS, "-o", bins["rust"], "bench/rival.rs")]))
    seen = {}
    for r in range(ROUNDS):
        for lang in ("blood", "rust") if r % 2 == 0 else ("rust", "blood"):
            for line in sh(bins[lang])[0].splitlines():
                name, med, low, total = line.split("\t")
                seen.setdefault(name, {}).setdefault(lang, []).append((int(med), int(low), total))
    rows = []
    for name, by in seen.items():
        if len({x[2] for xs in by.values() for x in xs}) != 1:
            sys.exit(f"{name}: checksums differ, timings are meaningless")
        ms = {k: [x[0] / 1e6 for x in v] for k, v in by.items()}
        rows.append({"name": name, "blood_ms": st.median(ms["blood"]), "rust_ms": st.median(ms["rust"]),
                     "blood_range": [min(ms["blood"]), max(ms["blood"])], "rust_range": [min(ms["rust"]), max(ms["rust"])]})
    return rows, {k: v.stat().st_size for k, v in bins.items()}


def toolchain():
    """Latency of the edit loop on a copy of this package, each `cold` run with an empty store."""
    t = {}
    add = lambda k, v: t.setdefault(k, []).append(v)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        for r in range(2):  # two empty stores
            p = pathlib.Path(d) / f"p{r}"
            shutil.copytree(ROOT / "labs", p / "labs")
            shutil.copy(ROOT / "package.blood", p)
            db = ["--db", p / "store"]
            add("check: empty store", sh("blood", *db, "check", cwd=p)[1])
            add("test: first run", sh("blood", *db, "test", cwd=p)[1])
            f = p / "labs/budget.blood"
            for i in range(2):
                f.write_text(f.read_text(encoding="utf8") + f"\npub fn extra{i}(x: u64) -> u64 {{ x + {i} }}\n", encoding="utf8", newline="\n")
                add("check: after adding one function", sh("blood", *db, "check", cwd=p)[1])
                add("test: after adding one function", sh("blood", *db, "test", cwd=p)[1])
                add("check: nothing changed", sh("blood", *db, "check", cwd=p)[1])
                add("test: nothing changed", sh("blood", *db, "test", cwd=p)[1])
    return {k: st.median(v) * 1000 for k, v in t.items()}


def main():
    OUT.mkdir(exist_ok=True)
    blood = sh("blood", "--version")[0].strip()
    version = re.search(r"\d+\.\d+\.\d+", blood)[0]
    env = {"date": time.strftime("%Y-%m-%d"), "blood": blood, "rustc": sh("rustc", "--version")[0].strip(),
           "rust_flags": " ".join(RUST_FLAGS), "os": platform.platform(), "cpu": cpu(), "threads": os.cpu_count(), "rounds": ROUNDS}
    rows, sizes = runtime()
    loop = toolchain()
    dest = ROOT / "results" / version
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "bench.json").write_text(json.dumps({"env": env, "runtime": rows, "binary_bytes": sizes, "toolchain_ms": loop}, indent=2) + "\n", encoding="utf8", newline="\n")
    md = [f"# 計測結果: Blood {version}", "", "`python scripts/bench.py` が生成する。手で編集しない。", ""]
    md += [f"- {k}: {v}" for k, v in env.items()]
    md += ["", "## 実行時間", "", "中央値（括弧内は各ラウンドの中央値の最小〜最大）。比は Blood / Rust で、1 未満なら Blood が速い。", "",
           "| 処理 | Blood ms | Rust ms | 比 |", "|---|---:|---:|---:|"]
    for r in rows:
        cell = lambda k: f"{r[k + '_ms']:.1f} ({r[k + '_range'][0]:.1f}〜{r[k + '_range'][1]:.1f})"
        md.append(f"| {r['name']} | {cell('blood')} | {cell('rust')} | {r['blood_ms'] / r['rust_ms']:.2f} |")
    md += ["", "## 開発ループ", "", "`labs/` だけのパッケージで測った、プロセス起動込みの中央値。", "", "| 操作 | ms |", "|---|---:|"]
    md += [f"| {k} | {v:.0f} |" for k, v in loop.items()]
    md += ["", f"実行ファイルのサイズ: Blood {sizes['blood']:,} B、Rust {sizes['rust']:,} B", ""]
    (dest / "bench.md").write_text("\n".join(md), encoding="utf8", newline="\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
