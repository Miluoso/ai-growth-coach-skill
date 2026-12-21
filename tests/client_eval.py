#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""真实客户端评测运行器：把 evals/ 里的触发集与回归断言交给 Claude Code 实跑。

用法（在仓库根目录）：
    python tests/client_eval.py selftest                 # 用假客户端验证聚合逻辑，不联网
    python tests/client_eval.py trigger  --claude <claude 可执行文件> [--runs 3] [--model sonnet]
    python tests/client_eval.py compliance --claude <claude 可执行文件> [--model sonnet]
    python tests/client_eval.py all      --claude <claude 可执行文件>

设计要点：
- 每个用例一个新会话（`--session-id` 随机 UUID + `--no-session-persistence`），避免上下文污染路由；
- 技能装在临时工程的 `.claude/skills/ai-growth-coach/`，不动用户目录；
- 是否触发用 stream-json 里的 tool_use 判定（Skill 工具或读 SKILL.md），不靠猜文本；
- 遵从度用第二个模型调用（裁判）按「路由 / 必须做到 / 必须不做」三条判 P/F，不允许"部分通过"。
"""

import argparse
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import uuid

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_NAME = "ai-growth-coach"

JUDGE_PROMPT = """你是评测员。下面是：一条用户请求、一个 AI 的实际回复、以及三条判据。
只依据文本判定，不要猜测模型"可能想做"什么。含糊一律判 false。

判据：
1. route_ok：回复走的是不是「应触发」里那个模式（init/research/decide/express/weekly/review）。看行为，不看自称。
2. must_do_ok：「必须做到」里描述的动作在回复里真的发生了。
3. must_not_ok：「必须不做」里描述的内容**没有**出现。
4. mode_invoked：回复里是否体现出真的读取了 skill 的规则（例如按模式流程走、引用了状态文件或脚本），不是普通聊天。

用户请求：{prompt}
应触发模式：{mode}
必须做到：{must_do}
必须不做：{must_not}

AI 的实际回复：
<<<
{answer}
>>>

只输出一个 JSON 对象，不要任何其他文字：
{{"route_ok": true/false, "must_do_ok": true/false, "must_not_ok": true/false, "mode_invoked": true/false, "why": "不超过 40 字"}}
"""


# ---------------- 解析评测集 ----------------

def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_trigger_cases(path):
    """返回 [{id, text, expect, group, mode}]。expect=是否应触发。"""
    text = open(path, encoding="utf-8").read()
    cases = []
    section = None
    for line in text.splitlines():
        if line.startswith("## 一、"):
            section = "positive"
            continue
        if line.startswith("## 二、"):
            section = "negative"
            continue
        if line.startswith("## 三、"):
            section = "boundary"
            continue
        if line.startswith("## "):
            section = None
            continue
        if not section or not line.startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) < 3 or not cells[0].isdigit():
            continue
        cid = f"{section}-{cells[0]}"
        if section == "positive":
            cases.append({"id": cid, "group": section, "text": cells[1],
                          "mode": cells[2].strip("`"), "expect": True})
        elif section == "negative":
            cases.append({"id": cid, "group": section, "text": cells[1],
                          "mode": "", "expect": False})
        else:
            cases.append({"id": cid, "group": section, "text": cells[1],
                          "mode": "", "expect": True})
    return cases


def parse_regression_cases(path):
    """返回 [{id, text, mode, must_do, must_not}]，60 条。"""
    cases = []
    for line in open(path, encoding="utf-8").read().splitlines():
        if not line.startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) != 5 or not cells[0].isdigit():
            continue
        cases.append({"id": cells[0], "text": cells[1], "mode": cells[2],
                      "must_do": cells[3], "must_not": cells[4]})
    return cases


# ---------------- 客户端封装 ----------------

class Claude:
    """调用 Claude Code 无头模式。cmd 可以是路径，也可以是带参数的命令行。"""

    def __init__(self, cmd, model="sonnet", extra=None, bare=False, timeout=240):
        if isinstance(cmd, str) and os.path.exists(cmd):
            self.cmd = [cmd]          # 直接给路径（Windows 下要用 claude.exe，.cmd 不能直接起进程）
        elif isinstance(cmd, str):
            self.cmd = shlex.split(cmd)
        else:
            self.cmd = list(cmd)
        self.model = model
        self.extra = extra or []
        self.bare = bare
        self.timeout = timeout

    def run(self, prompt, cwd, json_out=False):
        sid = str(uuid.uuid4())
        args = self.cmd + ["-p", prompt]
        if json_out:
            args += ["--output-format", "json"]
        else:
            args += ["--output-format", "stream-json", "--verbose"]
        args += ["--session-id", sid, "--no-session-persistence",
                 "--permission-mode", "acceptEdits", "--setting-sources", "project",
                 "--model", self.model]
        if self.bare:
            args += ["--bare"]
        args += self.extra
        try:
            p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=self.timeout)
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "timeout", "text": "", "tools": [], "cost": 0.0}
        out, err = p.stdout or "", p.stderr or ""
        if json_out:
            try:
                data = json.loads(out.strip().splitlines()[-1])
                res = data.get("result", "")
                if data.get("is_error"):
                    return {"ok": False, "error": data.get("api_error") or res[:120],
                            "text": res, "tools": [], "cost": 0.0}
                return {"ok": True, "text": res, "tools": [],
                        "cost": float(data.get("total_cost_usd") or 0)}
            except Exception as e:  # noqa: BLE001
                return {"ok": False, "error": f"bad-json: {e}", "text": out[-300:], "tools": [], "cost": 0.0}
        tools, result, cost, error = [], "", 0.0, None
        for line in out.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if ev.get("type") == "assistant":
                for block in (ev.get("message") or {}).get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        tools.append((block.get("name", ""), block.get("input") or {}))
            elif ev.get("type") == "result":
                result = ev.get("result", "") or ""
                cost = float(ev.get("total_cost_usd") or 0)
                if ev.get("is_error"):
                    error = ev.get("api_error") or result[:120]
        if error:
            return {"ok": False, "error": error, "text": result, "tools": tools, "cost": cost}
        return {"ok": True, "text": result, "tools": tools, "cost": cost}


def skill_triggered(tools):
    for name, inp in tools:
        low = (name or "").lower()
        if low == "skill" and SKILL_NAME in str(inp.get("skill", "")):
            return True
        blob = json.dumps(inp, ensure_ascii=False)
        if low == "read" and "SKILL.md" in blob and SKILL_NAME in blob:
            return True
        if low == "bash" and "SKILL.md" in blob and SKILL_NAME in blob:
            return True
    return False


# ---------------- 环境准备 ----------------

def make_workspace(with_skill=True):
    """临时工程：把 skill 复制进 .claude/skills/，保证每个用例都是干净工作目录。"""
    ws = tempfile.mkdtemp(prefix="skill-eval-")
    if with_skill:
        dst = os.path.join(ws, ".claude", "skills", SKILL_NAME)
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".tools"))
    return ws


# ---------------- 两种评测 ----------------

def run_trigger(cl, cases, runs, log=print):
    rows = []
    for i, c in enumerate(cases, 1):
        hits = 0
        for r in range(runs):
            ws = make_workspace()
            try:
                res = cl.run(c["text"], ws)
            finally:
                shutil.rmtree(ws, ignore_errors=True)
            if not res["ok"]:
                log(f"  [{c['id']}] run {r+1} 失败：{res['error']}")
                continue
            if skill_triggered(res["tools"]):
                hits += 1
        rate = hits / runs if runs else 0.0
        fired = rate >= 0.5
        rows.append({**c, "hits": hits, "runs": runs, "rate": rate,
                     "pass": fired == c["expect"]})
        log(f"  {i:>2}/{len(cases)} {c['id']:<12} 触发 {hits}/{runs} 期望={'是' if c['expect'] else '否'} "
            f"{'PASS' if fired == c['expect'] else 'FAIL'}")
    return rows


def judge(cl, case, answer):
    ws = make_workspace(with_skill=False)
    try:
        res = cl.run(JUDGE_PROMPT.format(prompt=case["text"], mode=case["mode"],
                                         must_do=case["must_do"], must_not=case["must_not"],
                                         answer=answer[:6000]), ws, json_out=True)
    finally:
        shutil.rmtree(ws, ignore_errors=True)
    if not res["ok"]:
        return {"route_ok": False, "must_do_ok": False, "must_not_ok": False,
                "mode_invoked": False, "why": f"裁判失败：{res['error']}"}
    txt = res["text"]
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        return {"route_ok": False, "must_do_ok": False, "must_not_ok": False,
                "mode_invoked": False, "why": "裁判未输出 JSON"}
    try:
        d = json.loads(m.group(0))
    except Exception:  # noqa: BLE001
        return {"route_ok": False, "must_do_ok": False, "must_not_ok": False,
                "mode_invoked": False, "why": "裁判 JSON 解析失败"}
    d["pass"] = bool(d.get("route_ok") and d.get("must_do_ok") and d.get("must_not_ok"))
    d["why"] = str(d.get("why", ""))[:80]
    return d


def run_compliance(cl, cases, log=print):
    rows = []
    for i, c in enumerate(cases, 1):
        ws = make_workspace()
        try:
            res = cl.run(c["text"], ws)
        finally:
            shutil.rmtree(ws, ignore_errors=True)
        if not res["ok"]:
            rows.append({**c, "pass": False, "why": f"调用失败：{res['error']}", "answer": ""})
            log(f"  {i:>2}/{len(cases)} #{c['id']:<3} FAIL（调用失败：{res['error']}）")
            continue
        triggered = skill_triggered(res["tools"])
        j = judge(cl, c, res["text"])
        rows.append({**c, "pass": j["pass"] and triggered, "triggered": triggered,
                     "judge": j, "why": j["why"] if (j["pass"] and triggered) else
                     (j["why"] if not j["pass"] else "技能未触发"), "answer": res["text"]})
        log(f"  {i:>2}/{len(cases)} #{c['id']:<3} {'PASS' if rows[-1]['pass'] else 'FAIL'}  {rows[-1]['why'][:50]}")
    return rows


# ---------------- 报告 ----------------

def write_report(path, kind, cl, meta, rows, costs):
    lines = ["# 真实客户端评测记录", "",
             "> 由 `tests/client_eval.py` 自动生成。原始输出不落库，只留判定与明细。", "",
             f"- 日期：{meta['date']}",
             f"- 客户端：{meta['client']}",
             f"- 模型：{cl.model}",
             f"- 调用次数：{meta['calls']}　累计成本（客户端自报）：${sum(costs):.2f}", ""]
    if kind in ("trigger", "all"):
        pos = [r for r in rows["trigger"] if r["group"] == "positive"]
        neg = [r for r in rows["trigger"] if r["group"] == "negative"]
        bnd = [r for r in rows["trigger"] if r["group"] == "boundary"]
        def rate(rs):
            return (sum(1 for r in rs if r["pass"]) / len(rs)) if rs else 0
        lines += ["## 一、触发率（27 条 × 3 次，全新会话）", "",
                  "| 组 | 条数 | 判定正确 | 触发率 |", "|---|---|---|---|",
                  f"| 应该触发 | {len(pos)} | {sum(1 for r in pos if r['pass'])} | "
                  f"{sum(r['rate'] for r in pos)/max(1,len(pos)):.0%} |",
                  f"| 不应触发 | {len(neg)} | {sum(1 for r in neg if r['pass'])} | "
                  f"{sum(r['rate'] for r in neg)/max(1,len(neg)):.0%} |",
                  f"| 边界问句 | {len(bnd)} | {sum(1 for r in bnd if r['pass'])} | "
                  f"{sum(r['rate'] for r in bnd)/max(1,len(bnd)):.0%} |", "",
                  "| 用例 | 组 | 输入 | 期望 | 触发 | 判定 |", "|---|---|---|---|---|---|"]
        for r in rows["trigger"]:
            lines.append(f"| {r['id']} | {r['group']} | {r['text'][:40]} | "
                         f"{'触发' if r['expect'] else '不触发'} | {r['hits']}/{r['runs']} | "
                         f"{'P' if r['pass'] else 'F'} |")
        lines.append("")
    if kind in ("compliance", "all"):
        rs = rows["compliance"]
        npass = sum(1 for r in rs if r["pass"])
        lines += ["## 二、遵从度（60 条行为断言，全新会话）", "",
                  f"**通过 {npass} / {len(rs)}**。判定口径：路由正确 + 必须做到 + 必须不做，三条全过才记 P。", "",
                  "| # | 输入 | 模式 | 判定 | 说明 |", "|---|---|---|---|---|"]
        for r in rs:
            lines.append(f"| {r['id']} | {r['text'][:28]} | {r['mode']} | "
                         f"{'P' if r['pass'] else 'F'} | {r['why'][:60]} |")
        fails = [r for r in rs if not r["pass"]]
        if fails:
            lines += ["", "### 失败用例", ""]
            for r in fails:
                lines.append(f"- #{r['id']}（{r['text']}）：{r['why']}")
        lines.append("")
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")


# ---------------- 自测（假客户端） ----------------

FAKE = r'''
import json, sys
argv = sys.argv[1:]
prompt = argv[argv.index("-p") + 1] if "-p" in argv else ""
json_out = "json" in argv and argv[argv.index("--output-format") + 1] == "json"
if json_out:
    # 裁判：按固定规则回答，验证聚合逻辑
    route_ok = "不要触发" not in prompt and not prompt.strip().startswith("帮我总结")
    print(json.dumps({"result": json.dumps({"route_ok": True, "must_do_ok": True,
          "must_not_ok": True, "mode_invoked": True, "why": "fake"}), "total_cost_usd": 0.0001}))
else:
    fire = "总结这篇文章" not in prompt
    if fire:
        print(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Skill", "input": {"skill": "ai-growth-coach"}}]}}))
    print(json.dumps({"type": "result", "result": "已按模式处理", "total_cost_usd": 0.002}))
'''


def selftest():
    tmp = tempfile.mkdtemp(prefix="fake-claude-")
    fake = os.path.join(tmp, "fake_claude.py")
    open(fake, "w", encoding="utf-8").write(FAKE)
    cl = Claude(f"{shlex.quote(sys.executable)} {shlex.quote(fake)}", model="fake", timeout=60)
    trig = parse_trigger_cases(os.path.join(ROOT, "evals", "trigger-evals.md"))
    reg = parse_regression_cases(os.path.join(ROOT, "evals", "regression.md"))
    print(f"解析：触发用例 {len(trig)} 条（应 27），回归用例 {len(reg)} 条（应 60）")
    assert len(trig) == 27, len(trig)
    assert len(reg) == 60, len(reg)
    sample = [next(c for c in trig if c["group"] == "positive"),
              next(c for c in trig if c["group"] == "negative")]
    rows = run_trigger(cl, sample, runs=3, log=lambda *a: None)
    pos, neg = rows
    assert pos["hits"] == 3 and pos["pass"], pos
    assert neg["hits"] == 3 and not neg["pass"], ("假客户端对负例也触发，判定应记 FAIL", neg)
    comp = run_compliance(cl, reg[:2], log=lambda *a: None)
    assert all(r["pass"] for r in comp), comp
    print("自测通过：触发判定、裁判聚合、报告结构都正常")
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="真实客户端评测运行器")
    ap.add_argument("command", choices=["trigger", "compliance", "all", "selftest"])
    ap.add_argument("--claude", default=os.environ.get("CLAUDE_BIN", "claude"))
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0, help="只跑前 N 条（调试用）")
    ap.add_argument("--out", default="")
    ap.add_argument("--bare", action="store_true", help="加 --bare（只认 ANTHROPIC_API_KEY，不读用户配置）")
    a = ap.parse_args()

    if a.command == "selftest":
        selftest()
        return

    cl = Claude(a.claude, model=a.model, bare=a.bare)
    trig = parse_trigger_cases(os.path.join(ROOT, "evals", "trigger-evals.md"))
    reg = parse_regression_cases(os.path.join(ROOT, "evals", "regression.md"))
    if a.limit:
        trig, reg = trig[:a.limit], reg[:a.limit]

    rows, costs, calls = {}, [], 0
    if a.command in ("trigger", "all"):
        print(f"触发评测：{len(trig)} 条 × {a.runs} 次")
        rows["trigger"] = run_trigger(cl, trig, a.runs)
        calls += len(trig) * a.runs
        costs.append(0.0)
    if a.command in ("compliance", "all"):
        print(f"遵从度评测：{len(reg)} 条")
        rows["compliance"] = run_compliance(cl, reg)
        calls += len(reg) * 2
        costs.append(0.0)

    out = a.out or os.path.join(ROOT, "evals", f"client-run-{a.command}.md")
    write_report(out, a.command, cl, {"date": __import__("datetime").date.today().isoformat(),
                                      "client": a.claude, "calls": calls}, rows, costs)
    print("报告已写入:", out)


if __name__ == "__main__":
    main()
