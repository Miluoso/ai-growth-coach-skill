#!/usr/bin/env python3
"""校验一份 growth-progress.md 是否符合本 skill 的账本规则（零依赖）。

用法：
    python scripts/check_progress.py growth-progress.md
    python scripts/check_progress.py templates/progress.md --template
    python scripts/check_progress.py examples/growth-progress.example.md --strict

退出码：0 通过；1 有错误；2 文件读不到。
`--strict` 把警告也当错误（CI 用）。
"""

import argparse
import re
import sys

# Windows 控制台默认代码页不是 UTF-8（英文系统为 cp1252），本脚本输出含中文与 ❌/⚠，
# 直接用默认编码打印会抛 UnicodeEncodeError，看上去像"脚本坏了"。这里强制 UTF-8。
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

RULES = "见 templates/progress.md 与 references/modes.md"


def section(text, keyword):
    """取某个二级标题下的正文"""
    m = re.search(rf"^##\s*[^#\n]*{keyword}[^\n]*\n(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def table_rows(block):
    rows = []
    for line in block.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)
    return rows[1:] if rows else []   # 去掉表头


class Result:
    def __init__(self):
        self.errors = []
        self.warns = []

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warns.append(msg)


def check(text, is_template=False):
    r = Result()

    # R1 schema
    m = re.search(r"^schema:\s*(\d+)\s*$", text, re.M)
    if not m:
        r.err("R1 缺 `schema: <整数>` 版本行。没有版本号的账本在换模板时会静默丢字段")
    elif int(m.group(1)) < 1:
        r.err(f"R1 schema 值非法：{m.group(1)}")

    # R2 必备章节
    required = ["基本信息", "DoD", "当前进度", "历史记录", "待解决卡点",
                "校准记录", "无 AI 基线", "迁移矩阵", "月度复盘", "断更记录", "迁移记录"]
    for kw in required:
        if not section(text, kw):
            r.err(f"R2 缺章节：`{kw}`（{RULES}）")

    # R3 两个梯子的取值域
    tiers = table_rows(section(text, "档位记录"))
    for cells in tiers:
        if len(cells) < 2:
            continue
        field, scaffold, intensity = (cells[0], cells[1], cells[2] if len(cells) > 2 else "")
        joined = " ".join(cells)
        sc = re.search(r"\b([ABC])\b", joined)
        if sc and sc.group(1) not in "ABC":
            r.err(f"R3 脚手架档只能是 A/B/C：{joined[:40]}")
        it = re.search(r"(陪伴|教练|考官)", joined)
        if field and "档位" in " ".join(tiers[0]) and not (sc or it) and not is_template:
            if not any(x in joined for x in ["—", "-", "待定", "未测", "?"]):
                r.warn(f"R3 档位行看不出档位：{joined[:40]}")
        break

    # R4 周次连续
    hist = table_rows(section(text, "历史记录"))
    weeks = []
    for cells in hist:
        m = re.match(r"^W(\d+)$", cells[0]) if cells else None
        if m:
            weeks.append(int(m.group(1)))
    if weeks:
        expect = list(range(1, len(weeks) + 1))
        if weeks != expect:
            r.err(f"R4 周次必须从 W1 连续递增，实际 {weeks}（周次断了就失去时间轴）")
    elif not is_template:
        r.warn("R4 历史记录里没有 Wn 行（刚开始用可以忽略）")

    # R5 DoD 状态值域
    dod_status = set()
    for cells in table_rows(section(text, "DoD")):
        for c in cells:
            for sym in ("✅", "🟡", "⬜", "❔"):
                if sym in c:
                    dod_status.add(sym)
    if not dod_status and not is_template:
        r.warn("R5 没找到 DoD 四档符号（✅/🟡/⬜/❔）；用 checkbox 记的话需在评审时补成四档")

    # R6 校准记录：把握度 + 带符号偏差（只查以日期开头的主表行，跳过子表）
    cal = [c for c in table_rows(section(text, "校准记录"))
           if c and re.match(r"^\d{1,2}/\d{1,2}$|^\d{4}-\d{2}-\d{2}$", c[0])]
    for cells in cal:
        joined = " ".join(cells)
        if not re.search(r"\d{1,3}\s*%", joined) and not is_template:
            r.warn(f"R6 校准行缺把握度百分比：{joined[:40]}")
        if "pp" in joined and not re.search(r"[+−-]\s*\d+\s*pp", joined):
            r.err(f"R6 偏差必须带符号（+ 高估 / − 低估）：{joined[:50]}")

    # R7 断更天数与起止一致
    for cells in table_rows(section(text, "断更记录")):
        if len(cells) < 3:
            continue
        start, end, days = cells[0], cells[1], cells[2]
        if not (re.match(r"^\d{1,2}/\d{1,2}$", start) and re.match(r"^\d{1,2}/\d{1,2}$", end)):
            continue
        try:
            s_m, s_d = map(int, start.split("/"))
            e_m, e_d = map(int, end.split("/"))
            from datetime import date
            delta = (date(2026, e_m, e_d) - date(2026, s_m, s_d)).days + 1
            if days.isdigit() and int(days) != delta:
                r.err(f"R7 断更天数与起止不符：{start}–{end} 应为 {delta} 天，表里写 {days}")
        except ValueError:
            pass

    # R8 迁移记录表
    mig = table_rows(section(text, "迁移记录"))
    if not mig:
        r.err("R8 缺迁移记录表（换模板时旧字段去了哪要留痕）")

    return r


def main():
    ap = argparse.ArgumentParser(description="校验 growth-progress.md 是否符合账本规则")
    ap.add_argument("path")
    ap.add_argument("--template", action="store_true", help="校验模板（允许占位空值）")
    ap.add_argument("--strict", action="store_true", help="警告也当错误")
    a = ap.parse_args()
    try:
        text = open(a.path, encoding="utf-8").read()
    except OSError as e:
        print(f"读不到 {a.path}: {e}", file=sys.stderr)
        sys.exit(2)
    r = check(text, a.template)
    for e in r.errors:
        print(f"❌ {e}")
    for w in r.warns:
        print(f"⚠  {w}")
    if not r.errors and not r.warns:
        print(f"✅ {a.path}：全部规则通过")
    else:
        print(f"\n错误 {len(r.errors)} · 警告 {len(r.warns)}")
    sys.exit(1 if r.errors or (a.strict and r.warns) else 0)


if __name__ == "__main__":
    main()
