"""人工体检脚本（不属于 unittest，会跑网络、耗时）。产物记录在 evals/verification.md。

    python tests/manual_checks.py runs      # 同目录重复 5 次 + 三种目录形态 + 版本
    python tests/manual_checks.py robust    # 命令行边界输入扫查
"""

import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def _env():
    return dict(os.environ, PYTHONIOENCODING="utf-8")


# ---------------- 重复运行与目录形态 ----------------

def _force_rm(path):
    """Windows 上 .git 里的只读文件会让 rmtree 静默失败。"""
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                os.chmod(os.path.join(root, f), 0o666)
            except OSError:
                pass
    shutil.rmtree(path, ignore_errors=True)


def run_suite(path):
    t0 = time.time()
    p = subprocess.run([PY, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=path,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=_env())
    dt = time.time() - t0
    out = (p.stdout or "") + (p.stderr or "")
    cases = next((l.split()[1] for l in out.splitlines() if l.startswith("Ran ")), "?")
    m = re.search(r"skipped=(\d+)", out)
    return dict(exit=p.returncode, ok="\nOK" in out, cases=cases,
                skipped=int(m.group(1)) if m else 0, seconds=round(dt, 2))


def clone(base, name, keep_git):
    dest = os.path.join(base, name)
    if os.path.exists(dest):
        _force_rm(dest)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    ignore = shutil.ignore_patterns("__pycache__") if keep_git else \
        shutil.ignore_patterns(".git", "__pycache__")
    shutil.copytree(ROOT, dest, ignore=ignore, dirs_exist_ok=True)
    return dest


def cmd_runs():
    base = os.path.join(tempfile.gettempdir(), "verify-runs")
    if os.path.exists(base):
        _force_rm(base)

    print("== 同目录重复 5 次 ==")
    times = []
    for i in range(1, 6):
        r = run_suite(ROOT)
        times.append(r["seconds"])
        print(f"  run {i}: cases={r['cases']} skipped={r['skipped']} "
              f"{'OK' if r['ok'] else 'FAILED'} exit={r['exit']} {r['seconds']}s")
    print(f"  中位 {statistics.median(times)}s  极差 {round(max(times) - min(times), 2)}s")

    print("\n== 三种目录形态 ==")
    for label, path in [
        ("README 装法（ai-growth-coach，无 .git）", clone(base, "A/ai-growth-coach", False)),
        ("任意目录名（random-name-xyz，带 .git）", clone(base, "B/random-name-xyz", True)),
        ("中文 + 空格（无 .git）", clone(base, "C/我的技能 clone", False)),
    ]:
        r = run_suite(path)
        print(f"  {label:<40} dir={os.path.basename(path):<22} cases={r['cases']} "
              f"skipped={r['skipped']} {'OK' if r['ok'] else 'FAILED'} exit={r['exit']}")

    print("\n== Python 版本 ==")
    seen = set()
    for cand in (shutil.which("python"), shutil.which("python3"),
                 r"C:\Users\guo20\AppData\Roaming\LobsterAI\runtimes\python-win\python.exe"):
        if not cand or not os.path.exists(cand) or os.path.realpath(cand) in seen:
            continue
        seen.add(os.path.realpath(cand))
        v = subprocess.run([cand, "-V"], capture_output=True, text=True).stdout.strip()
        r = subprocess.run([cand, "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=_env())
        out = (r.stdout or "") + (r.stderr or "")
        cases = next((l.split()[1] for l in out.splitlines() if l.startswith("Ran ")), "?")
        print(f"  {v:<12} cases={cases} {'OK' if chr(10) + 'OK' in out else 'FAILED'} exit={r.returncode}")


# ---------------- 边界输入 ----------------

def run_cli(args, cwd=None):
    p = subprocess.run([PY] + args, cwd=cwd or ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=_env(), timeout=120)
    out = (p.stdout or "") + (p.stderr or "")
    note = ""
    for line in out.splitlines():
        if line.startswith("Traceback"):
            note = "TRACEBACK"
            break
        if line.startswith(("❌", "⚠", "读不到")):
            note = line.strip()[:60]
            break
    return p.returncode, note


def cmd_robust():
    tmp = tempfile.mkdtemp(prefix="robust-")
    open(os.path.join(tmp, "empty.md"), "w", encoding="utf-8").close()
    with open(os.path.join(tmp, "junk.md"), "w", encoding="utf-8") as f:
        f.write("# 随便写点\n\n没有 schema，没有章节。\n")
    src = open(os.path.join(ROOT, "examples", "growth-progress.example.md"), encoding="utf-8").read()
    with open(os.path.join(tmp, "crlf.md"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(src)
    with open(os.path.join(tmp, "bom.md"), "w", encoding="utf-8-sig", newline="\n") as f:
        f.write(src)

    cases = [
        ("lit: 空查询", ["scripts/lit_search.py", ""]),
        ("lit: 只有空格", ["scripts/lit_search.py", "   "]),
        ("lit: since 非数字", ["scripts/lit_search.py", '"x"', "--since", "abc"]),
        ("lit: limit 0", ["scripts/lit_search.py", '"spacing effect"', "--limit", "0"]),
        ("lit: limit 负数", ["scripts/lit_search.py", '"spacing effect"', "--limit", "-3"]),
        ("lit: 畸形 DOI", ["scripts/lit_search.py", "--verify", "not-a-doi"]),
        ("lit: 空 DOI", ["scripts/lit_search.py", "--verify", ""]),
        ("lit: 雪球垃圾种子", ["scripts/lit_search.py", "--snowball", "zzzz-not-exist-9999"]),
        ("lit: ISSN 非法", ["scripts/lit_search.py", "--journal-issn", "nope", "--limit", "1"]),
        ("lit: 缺文件批量核验", ["scripts/lit_search.py", "--verify-file", os.path.join(tmp, "nope.md")]),
        ("lit: recent 0", ["scripts/lit_search.py", "--recent", "0", "--limit", "1"]),
        ("lit: 未知 source", ["scripts/lit_search.py", '"x"', "--source", "nope"]),
        ("prog: 不存在文件", ["scripts/check_progress.py", os.path.join(tmp, "nope.md")]),
        ("prog: 空文件", ["scripts/check_progress.py", os.path.join(tmp, "empty.md")]),
        ("prog: 随机文本", ["scripts/check_progress.py", os.path.join(tmp, "junk.md")]),
        ("prog: CRLF 示例", ["scripts/check_progress.py", os.path.join(tmp, "crlf.md")]),
        ("prog: BOM 示例", ["scripts/check_progress.py", os.path.join(tmp, "bom.md")]),
        ("prog: 模板 --strict", ["scripts/check_progress.py", "templates/progress.md", "--template", "--strict"]),
        ("prog: 示例 --strict", ["scripts/check_progress.py", "examples/growth-progress.example.md", "--strict"]),
    ]
    print(f"{'用例':<24}{'exit':>5}  现象")
    print("-" * 76)
    bad = []
    for label, args in cases:
        code, note = run_cli(args)
        flag = ""
        if note == "TRACEBACK":
            flag = "崩溃 ← 要修"
            bad.append((label, "traceback"))
        elif code not in (0, 1, 2, 3):
            flag = "异常退出码 ← 要修"
            bad.append((label, f"exit {code}"))
        print(f"{label:<24}{code:>5}  {note or ('正常' if code == 0 else '')} {flag}")
    code, note = run_cli([os.path.join(ROOT, "scripts", "check_progress.py"),
                          os.path.join(ROOT, "examples", "growth-progress.example.md")], cwd=tmp)
    print(f"{'prog: 从其他 cwd 跑':<24}{code:>5}  {note or '正常'}")
    if code != 0:
        bad.append(("check_progress 依赖 cwd", str(code)))
    print("\n需修项:", bad if bad else "无")
    return 1 if bad else 0


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "runs"
    if what == "runs":
        cmd_runs()
    elif what == "robust":
        sys.exit(cmd_robust())
    else:
        print(__doc__)
        sys.exit(2)
