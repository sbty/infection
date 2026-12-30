"""Time gpu/main.blood on the hardware GPU and on WARP, Windows' software renderer. Windows only.

Run it alone. Writes results/<version>/gpu.json and gpu.md.
"""
import json, os, platform, re, statistics as st, subprocess, sys, time

from bench import OUT, ROOT, cpu, sh

ROUNDS = 3


def run(warp):
    env = {k: v for k, v in os.environ.items() if k != "BLOOD_UI_FORCE_WARP"} | ({"BLOOD_UI_FORCE_WARP": "1"} if warp else {})
    r = subprocess.run([str(OUT / "gpu.exe"), "--headless-render", str(OUT / "gpu.png")], env=env, capture_output=True, text=True, encoding="utf8", timeout=60)
    if r.returncode:
        sys.exit(f"gpu.exe exited {r.returncode}\n{r.stdout}{r.stderr}")
    return [tuple(map(int, l.split("\t"))) for l in r.stdout.splitlines() if re.fullmatch(r"\d+(\t\d+){3}", l)]


def main():
    if os.name != "nt":
        sys.exit("this script compares Direct3D 12 with WARP, so it needs Windows")
    OUT.mkdir(exist_ok=True)
    sh("blood", "build", "-o", OUT / "gpu.exe", cwd=ROOT / "gpu")
    seen = {}
    for _ in range(ROUNDS):
        for name in ("gpu", "warp"):
            for n, build, frame, lit in run(name == "warp"):
                seen.setdefault(n, {}).setdefault(name, []).append((build / 1e6, frame / 1e6, lit))
    rows = []
    for n, by in seen.items():
        if len({x[2] for xs in by.values() for x in xs}) != 1:
            sys.exit(f"{n} triangles: lit pixels differ, timings are meaningless")
        rows.append({"triangles": n, "lit_pixels": by["gpu"][0][2], "build_ms": st.median(x[0] for x in by["gpu"]),
                     **{f"{k}_ms": st.median(x[1] for x in v) for k, v in by.items()}})
    blood = sh("blood", "--version")[0].strip()
    version = re.search(r"\d+\.\d+\.\d+", blood)[0]
    adapters = sh("powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name + ' ' + $_.DriverVersion }) -join ', '")[0].strip()
    env = {"date": time.strftime("%Y-%m-%d"), "blood": blood, "os": platform.platform(), "cpu": cpu(), "adapters": adapters, "rounds": ROUNDS}
    dest = ROOT / "results" / version
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "gpu.json").write_text(json.dumps({"env": env, "frames": rows}, indent=2) + "\n", encoding="utf8", newline="\n")
    md = [f"# GPU 計測結果: Blood {version}", "", "`python scripts/bench_gpu.py` が生成する。手で編集しない。", ""]
    md += [f"- {k}: {v}" for k, v in env.items()]
    md += ["", "1280x800 の画面外描画で、シーン構築、投入、描画完了待ち、画素の読み戻しまでを含む 1 フレームの中央値。", "",
           "| 三角形 | うち構築 ms | GPU ms | WARP ms | WARP / GPU |", "|---:|---:|---:|---:|---:|"]
    for r in rows:
        w = r.get("warp_ms")
        md.append(f"| {r['triangles']:,} | {r['build_ms']:.2f} | {r['gpu_ms']:.1f} | " + (f"{w:.1f} | {w / r['gpu_ms']:.0f} |" if w else "省略 | - |"))
    md += ["", "「省略」は、前の規模で 1 フレームが 100 ms を超えたため測っていない。", ""]
    (dest / "gpu.md").write_text("\n".join(md), encoding="utf8", newline="\n")
    print("\n".join(md))


main()
