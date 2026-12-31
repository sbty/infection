"""One command that says whether this repository still matches the installed Blood compiler."""
import json, pathlib, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
PIN = re.search(r'toolchain: "(.+?)"', (ROOT / "package.blood").read_text(encoding="utf8"))[1]


def sh(*cmd, cwd=ROOT):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf8")
    return r.returncode, (r.stdout + r.stderr).strip()


def versions():
    bad = [] if f"blood {PIN} " in sh("blood", "--version")[1] else ["installed compiler differs from the pin"]
    for f in [*(ROOT / "wiki").glob("*.md"), *(ROOT / "skills").glob("*/SKILL.md")]:
        if f"blood: {PIN}\n" not in f.read_text(encoding="utf8"):
            bad.append(f"{f.relative_to(ROOT)} is not marked blood: {PIN}")
    for name in ("gpu", "expense", "look"):
        if f'toolchain: "{PIN}"' not in (ROOT / name / "package.blood").read_text(encoding="utf8"):
            bad.append(f"{name}/package.blood is not pinned to {PIN}")
    for name, mark in (("workspace.blood", f'toolchain: "{PIN}"'), ("AGENTS.md", f"Blood {PIN} ")):
        if mark not in (ROOT / "kit/template" / name).read_text(encoding="utf8"):
            bad.append(f"kit/template/{name} is not pinned to {PIN}")
    if not (ROOT / "results" / PIN / "bench.json").exists():
        bad.append(f"no benchmark results for {PIN}")
    return len(bad), "\n".join(bad) or f"pin {PIN}"


def package():
    """Steps share one store, so they run in order."""
    for step in ("check", "lint", "test"):
        rc, out = sh("blood", step)
        if rc:
            return rc, f"blood {step}\n{out}"
    return 0, out.splitlines()[-1]


def gpu():
    """Type-checks only: drawing needs a GPU. The first run downloads the locked `ui` package."""
    for step in ("check", "lint"):
        rc, out = sh("blood", step, cwd=ROOT / "gpu")
        if rc:
            return rc, f"blood {step} (gpu)\n{out}"
    return 0, out.splitlines()[-1]


def tool(name):
    for step in ("check", "lint", "test"):
        rc, out = sh("blood", step, cwd=ROOT / name)
        if rc:
            return rc, f"blood {step} ({name})\n{out}"
    return 0, out.splitlines()[-1]


def expense():
    return tool("expense")


def look():
    """The first run downloads the locked `image` package."""
    return tool("look")


def kit():
    """A generated project must pass, and its hook must report bad edits and stay quiet otherwise."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        p = pathlib.Path(d) / "demo"
        rc, out = sh(sys.executable, "kit/new.py", str(p))
        for step in ("check", "lint", "test"):
            rc, out = (rc, out) if rc else sh("blood", step, cwd=p)
        if rc:
            return rc, out
        hook = json.loads((p / ".claude/settings.json").read_text(encoding="utf8"))["hooks"]["PostToolUse"][0]["hooks"][0]
        args = [a.replace("${CLAUDE_PROJECT_DIR}", str(p)) for a in hook["args"]]
        cases = [  # file, content, expected exit code, expected text
            ("core/a.blood", "namespace core\npriv fn one() -> u64 { 1 }\n", 0, ""),
            ("notes.md", "let mut", 0, ""),
            ("core/a.blood", "namespace core\npriv fn one() -> u64 {\n    let mut n: u64 = 1\n    n\n}\n", 2, "old_syntax"),
            ("core/a.blood", 'namespace core\npub fn main() fails { std.sys.IoError } { provide { std.sys.SystemStdio } { std.sys.Stdio.write_out("x")? } }\n', 2, "does not declare capability"),
        ]
        for name, text, want, say in cases:
            (p / name).write_text(text, encoding="utf8", newline="\n")
            r = subprocess.run([sys.executable, *args], input=json.dumps({"tool_input": {"file_path": str(p / name)}}), capture_output=True, text=True, encoding="utf8")
            if r.returncode != want or say not in r.stderr:
                return 1, f"hook on {name}: exit {r.returncode}, wanted {want} with {say!r}\n{r.stderr}"
    return 0, f"template and {len(cases)} hook cases"


def snippets():
    """Every ```blood block in the wiki and skill must type-check as a package of its own."""
    count = 0
    for f in [*(ROOT / "wiki").glob("*.md"), *(ROOT / "skills").glob("*/SKILL.md")]:
        for code in re.findall(r"```blood\n(.*?)```", f.read_text(encoding="utf8"), re.S):
            count += 1
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
                (pathlib.Path(d) / "package.blood").write_text('Package { name: "app" }\n', encoding="utf8")
                (pathlib.Path(d) / "main.blood").write_text(code, encoding="utf8", newline="\n")
                for step in ("check", "test"):
                    rc, out = sh("blood", step, cwd=d)
                    if rc:
                        return rc, f"{f.relative_to(ROOT)} block {count}: blood {step}\n{out}"
    return 0, f"{count} blocks"


def refusals():
    rc, out = sh(sys.executable, "scripts/refusals.py")
    return rc, out if rc else f"{len(out.splitlines())} cases"


jobs = [versions, package, gpu, expense, look, kit, snippets, refusals]
with ThreadPoolExecutor() as pool:
    results = list(pool.map(lambda j: j(), jobs))
for job, (rc, out) in zip(jobs, results):
    print(f"{'FAIL' if rc else 'ok  '} {job.__name__}: {out}")
sys.exit(any(rc for rc, _ in results))
