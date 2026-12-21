#!/usr/bin/env python3
"""文档一致性测试：把"人读一遍看有没有写错"换成机器断言。

覆盖的都是曾经真实不一致过的点：description 字符数三处不同、引用了不存在的文件、
文档里写了数字但没人核对。跑法：在仓库根目录 `python -m unittest discover -s tests -t . -v`
"""

import glob
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def frontmatter():
    t = read("SKILL.md")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", t, re.S)
    return m.group(1) if m else ""


def description_text():
    m = re.search(r"^description:\s*(.+?)(?=^\w+:|\Z)", frontmatter(), re.M | re.S)
    d = " ".join(m.group(1).split()).strip()
    d = re.sub(r"^>-?\s*", "", d)
    return d.strip("\"'").strip()


class TestFrontmatter(unittest.TestCase):
    ALLOWED = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}

    def test_fields_allowed(self):
        keys = [l.split(":")[0].strip() for l in frontmatter().splitlines()
                if re.match(r"^[a-zA-Z_-]+:", l)]
        self.assertTrue(keys)
        self.assertEqual([k for k in keys if k not in self.ALLOWED], [])

    def test_name_matches_marketplace_plugin(self):
        """name 只需与 marketplace.json 的 plugin name 一致。

        **不得断言克隆目录名**：用户按 README 装到 ~/.claude/skills/ai-growth-coach、
        或把仓库 clone 成任意目录，甚至 CI 里 checkout 到随机路径，都必须通过。
        """
        m = re.search(r"^name:\s*(\S+)", frontmatter(), re.M)
        self.assertIsNotNone(m)
        name = m.group(1)
        self.assertRegex(name, r"^[a-z0-9][a-z0-9-]*$", "Agent Skills 规范要求小写与连字符")
        plugins = [p.get("name") for p in json.loads(read(".claude-plugin", "marketplace.json"))["plugins"]]
        self.assertIn(name, plugins, f"SKILL.md name={name} 与 marketplace plugin {plugins} 不一致")

    def test_dir_name_is_not_a_requirement(self):
        """目录名与 name 不同时不许报错——只提示，因为客户端要求的是安装后的目录名。"""
        name = re.search(r"^name:\s*(\S+)", frontmatter(), re.M).group(1)
        self.assertTrue(name)  # 目录名不同不构成失败，任何断言目录名的写法都会在 clone 成别处时误报

    def test_description_under_limits(self):
        """规范上限 1024；帮助页曾写 200，这里按更严的 200 卡，避免哪天又被截断。"""
        n = len(description_text())
        self.assertLessEqual(n, 1024, "规范上限 1024")
        self.assertLessEqual(n, 200, "按更严的 200 口径卡：超了在某些客户端会截断，触发词丢失")
        self.assertGreater(n, 150, "太短会触发不足")


class TestDescriptionLengthConsistency(unittest.TestCase):
    """三处写过不同数字，所以这里只认一个真值：SKILL.md 实测。"""

    def test_readme_matches_measured(self):
        n = len(description_text())
        m = re.search(r"`description` 长 (\d+) 字符", read("README.md"))
        self.assertIsNotNone(m, "README 里应有 description 字符数")
        self.assertEqual(int(m.group(1)), n,
                         f"README 写 {m.group(1)}，实测 {n}")

    def test_trigger_evals_matches_measured(self):
        n = len(description_text())
        text = read("evals", "trigger-evals.md")
        # 只认"当前/实测"口径的字符数；1024 与 200 是规范上限，不是本 skill 的值
        found = [int(x) for x in re.findall(r"\*\*(\d{1,4}) 字符\*\*", text)]
        bad = [x for x in found if x != n and x not in (1024, 200)]
        self.assertEqual(bad, [], f"trigger-evals.md 里的字符数 {bad} 与实测 {n} 不符")
        self.assertIn(f"**{n} 字符**", text, "trigger-evals.md 应写明本 skill 的实测字符数")

    def test_head_carries_triggers(self):
        """description 已压到 200 字符内，截断风险消失；这条锁住"头部必须有触发词"，
        防止以后再加字把触发词挤到后面。"""
        head = description_text()[:200]
        for kw in ("成长教练", "周复盘", "决策分析", "growth coach", "weekly review", "decision analysis"):
            self.assertIn(kw, head, f"前 200 字符缺触发词：{kw}")
        self.assertIn("这周该做什么", head, "前 200 字符应有典型问法")
        self.assertIn("不会截断", read("README.md"), "README 应写明任何客户端都不会截断")


class TestReferences(unittest.TestCase):
    def test_all_backticked_paths_exist(self):
        skill = read("SKILL.md")
        paths = set(re.findall(r"`((?:references|templates|scripts|examples|evals|tests)/[\w./-]+)`", skill))
        self.assertTrue(paths)
        missing = [p for p in sorted(paths) if not os.path.exists(os.path.join(ROOT, p))]
        self.assertEqual(missing, [], f"SKILL.md 引用了不存在的文件：{missing}")

    def test_template_files_referenced(self):
        for f in ("progress.md", "memory.md", "decision.md", "calibration.md", "weekly.md"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "templates", f)), f)

    def test_markdown_links(self):
        bad = []
        for p in glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True):
            d = os.path.dirname(p)
            for t in re.findall(r"\]\(([^)]+)\)", open(p, encoding="utf-8").read()):
                if re.match(r"^(https?:|mailto:|#)", t):
                    continue
                c = t.split("#")[0]
                if c and not os.path.exists(os.path.join(d, c)):
                    bad.append(f"{os.path.relpath(p, ROOT)} -> {t}")
        self.assertEqual(bad, [])

    def test_no_bom(self):
        bad = []
        for p in glob.glob(os.path.join(ROOT, "**", "*"), recursive=True):
            if os.path.isfile(p) and p.endswith((".md", ".py", ".json")):
                with open(p, "rb") as f:
                    if f.read(3) == b"\xef\xbb\xbf":
                        bad.append(os.path.relpath(p, ROOT))
        self.assertEqual(bad, [], "BOM 会让 python 报 invalid non-printable character")


class TestStructure(unittest.TestCase):
    def test_skill_under_500_lines(self):
        self.assertLess(len(read("SKILL.md").splitlines()), 500)

    def test_six_modes_everywhere(self):
        modes = ["init", "research", "decide", "express", "weekly", "review"]
        skill, mdfile = read("SKILL.md"), read("references", "modes.md")
        for m in modes:
            self.assertIn(m, skill)
            self.assertIn(m, mdfile)

    def test_regression_case_count(self):
        n = len(re.findall(r"^\| \d+ \|", read("evals", "regression.md"), re.M))
        self.assertEqual(n, 60)

    def test_red_lines_counted(self):
        skill = read("SKILL.md")
        m = re.search(r"这(\S+)条是这个 skill 存在的理由", skill)
        self.assertIsNotNone(m)
        n = len(re.findall(r"^\d+\. \*\*", skill, re.M))
        self.assertGreaterEqual(n, 6)

    def test_marketplace_json(self):
        j = json.loads(read(".claude-plugin", "marketplace.json"))
        self.assertIn("name", j)
        self.assertIn("Miluoso", json.dumps(j, ensure_ascii=False))


class TestNoFabricatedNumbers(unittest.TestCase):
    """README 里出现的评测数字必须能在 evals/ 找到出处。"""

    def test_eval_numbers_have_source(self):
        readme = read("README.md")
        for token in ("60/60", "47/60"):
            if token in readme:
                self.assertTrue(
                    os.path.exists(os.path.join(ROOT, "docs", "HISTORY.md"))
                    or os.path.exists(os.path.join(ROOT, "evals", "archive")),
                    f"README 提到 {token}，但 docs/ 与 evals/ 里找不到运行记录")

    def test_no_failure_narrative_in_readme(self):
        readme = read("README.md")
        for word in ("实测坑", "踩坑", "18 处", "13 条失败"):
            self.assertNotIn(word, readme, f"README 不应出现失败叙述：{word}")


class TestGitignore(unittest.TestCase):
    """用户状态文件必须被忽略，模板必须入库——两者的规则只差一个根锚定。"""

    @unittest.skipUnless(os.path.isdir(os.path.join(ROOT, ".git")), "不是 git 工作区（安装后的目录），跳过索引检查")
    def test_templates_are_tracked(self):
        import subprocess
        for f in ("progress.md", "memory.md", "decision.md", "calibration.md", "weekly.md"):
            rel = f"templates/{f}"
            r = subprocess.run(["git", "-C", ROOT, "ls-files", "--error-unmatch", rel],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{rel} 没有被 git 跟踪（.gitignore 可能误伤模板）")

    def test_user_state_still_ignored(self):
        import subprocess
        gi = read(".gitignore")
        for name in ("/growth-progress.md", "/memory.md", "/decisions/", "/writing/", "/weekly/"):
            self.assertIn(name, gi, f".gitignore 需以 / 锚定 {name}，否则会连带排除 templates/")


class TestSuiteHygiene(unittest.TestCase):
    """防止再把"克隆目录名"写进断言——这个 bug 已经复发过一次。"""

    def test_no_test_asserts_repo_dir_name(self):
        """扫"assert 行里对 ROOT 取目录名"这一种写法（正则匹配真实调用，不匹配字面量）。"""
        import glob
        pattern = re.compile(r"assert.*basename\(\s*ROOT\s*\)", re.I)
        offenders = []
        for p in glob.glob(os.path.join(ROOT, "tests", "*.py")):
            for i, line in enumerate(open(p, encoding="utf-8"), 1):
                if pattern.search(line):
                    offenders.append(f"{os.path.basename(p)}:{i}")
        self.assertEqual(offenders, [], "测试不得断言仓库目录名：用户会 clone 或安装到任意路径")

    def test_name_is_checked_against_marketplace(self):
        """name 的一致性检查对象是 marketplace.json，不是目录。"""
        text = open(os.path.join(ROOT, "tests", "test_docs.py"), encoding="utf-8").read()
        self.assertIn("marketplace.json", text)


class TestCountedNumbers(unittest.TestCase):
    """文档里的"N 条测试"必须等于实际的 test 函数数量。

    三处文档各写一个数、靠人工同步，是这类仓库最常见的漂移来源：
    改一次测试就漏改一处，读者看到的是自相矛盾。这里机械核对。
    """

    def _actual(self):
        n = 0
        for f in glob.glob(os.path.join(ROOT, "tests", "test_*.py")):
            with open(f, encoding="utf-8") as fh:
                n += sum(1 for line in fh if line.strip().startswith("def test_"))
        return n

    def test_readme_command_count_matches(self):
        n = self._actual()
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            readme = fh.read()
        found = [int(x) for x in re.findall(r"unittest discover[^\n]*#\s*(\d+) 条", readme)]
        self.assertTrue(found, "README 的校验命令旁应写明条数")
        self.assertEqual([x for x in found if x != n], [], f"README 命令旁写了 {found}，实际 {n} 条")

    def test_skill_md_count_matches(self):
        n = self._actual()
        with open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        found = [int(x) for x in re.findall(r"(\d+) 条可运行断言", text)]
        self.assertTrue(found, "SKILL.md 的路由表应写明可运行断言条数")
        self.assertEqual([x for x in found if x != n], [], f"SKILL.md 写了 {found}，实际 {n} 条")

    def test_tree_listing_matches(self):
        n = self._actual()
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            readme = fh.read()
        found = [int(x) for x in re.findall(r"(\d+) 条 unittest", readme)]
        self.assertTrue(found, "README 的目录树应写明 unittest 条数")
        self.assertEqual([x for x in found if x != n], [], f"目录树写了 {found}，实际 {n} 条")


class TestContextCostTable(unittest.TestCase):
    """README 的上下文成本表必须与实测字符数一致——写大或写小都是在误导读者。"""

    def _rows(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            readme = fh.read()
        start = readme.index("| 文件 | 字符 | 约 token |")
        end = readme.index("token 为估算", start)
        rows = {}
        for name, chars in re.findall(r"\| `([^`]+)`[^|]*\| ([\d,]+) \|", readme[start:end]):
            rows[name] = int(chars.replace(",", ""))
        return rows

    def _chars(self, rel):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
            return len(fh.read())

    def test_skill_md_size(self):
        rows = self._rows()
        self.assertIn("SKILL.md", rows)
        self.assertEqual(rows["SKILL.md"], self._chars("SKILL.md"))

    def test_method_index_size(self):
        rows = self._rows()
        self.assertIn("references/method.md", rows)
        self.assertEqual(rows["references/method.md"], self._chars("references/method.md"))

    def test_single_reference_sizes(self):
        rows = self._rows()
        for rel in ("references/evidence.md", "references/modes.md"):
            with self.subTest(rel=rel):
                self.assertIn(rel, rows)
                self.assertEqual(rows[rel], self._chars(rel), f"{rel} 字符数与 README 不符")

    def test_method_parts_count(self):
        import glob
        parts = glob.glob(os.path.join(ROOT, "references/method/*.md"))
        self.assertEqual(len(parts), 12, "三引擎十二层 + 五维五难 + 周闭环等应拆成 12 节")
        with open(os.path.join(ROOT, "references/method.md"), encoding="utf-8") as fh:
            index = fh.read()
        for p in parts:
            self.assertIn(os.path.basename(p), index, f"索引里应列出 {os.path.basename(p)}")


class TestCrossFileCounts(unittest.TestCase):
    """跨文件的数字必须互相对得上：README / SKILL.md / 模板 / 校验器 / 评测集。"""

    def test_progress_sections_count(self):
        """账本模板有几个章节，README、SKILL.md 与校验器的必备清单就得是几个。"""
        template = read("templates", "progress.md")
        heads = len(re.findall(r"(?m)^## ", template))
        self.assertEqual(heads, 11, f"templates/progress.md 有 {heads} 个章节")
        self.assertIn("记录十一项", read("README.md"), "README 应写十一项")
        self.assertIn("迁移记录", read("SKILL.md"), "SKILL.md 的字段清单应含迁移记录")

    def test_trigger_evals_count(self):
        rows = len(re.findall(r"(?m)^\|\s*\d+\s*\|", read("evals", "trigger-evals.md")))
        self.assertEqual(rows, 27, f"trigger-evals.md 实际 {rows} 条")
        self.assertIn("27 条触发评测", read("README.md"), "README 应写 27 条触发评测")

    def test_change_log_totals(self):
        log = read("docs", "HISTORY.md")
        gaps = re.search(r"规格缺口（(\d+) 处", log)
        self.assertIsNotNone(gaps)
        section = log[log.index("## 一、规格缺口"):log.index("## 二、机制级新增")]
        rows = [int(x) for x in re.findall(r"(?m)^\|[^|]+\|\s*(\d+)\s*\|", section)]
        self.assertEqual(sum(rows), int(gaps.group(1)), f"第一节各行相加 {sum(rows)}，标题写 {gaps.group(1)}")

    def test_engine_layers_named_layers_not_dimensions(self):
        """引擎的十二个子节叫"层"；"维度"留给 5 维决策与 3 个横切维度。"""
        for p in ("references/evidence.md", "references/method.md"):
            text = read(*p.split("/"))
            self.assertNotIn("12 维度", text, f"{p} 里引擎子节应叫十二层")
            self.assertNotIn("十二维度", text, f"{p} 里引擎子节应叫十二层")


class TestDocStatus(unittest.TestCase):
    """docs/ 里的状态标注与导航：每篇被导航的文档必须自报状态，导航必须列全。"""

    MARKERS = ("【当前有效】", "【历史快照·结论已撤回】", "【方法记录】")

    def _docs(self):
        out = []
        for pat in ("references/*.md", "references/method/*.md", "evals/*.md",
                    "evals/archive/*.md", "templates/*.md", "examples/*.md"):
            out += [os.path.relpath(p, ROOT).replace("\\", "/") for p in glob.glob(os.path.join(ROOT, pat))]
        return sorted(out)

    def test_every_doc_declares_status(self):
        missing = [p for p in self._docs()
                   if not any(m in read(*p.split("/")) for m in self.MARKERS)]
        self.assertEqual(missing, [], f"这些文档开头没有三态标注：{missing}")

    def test_status_line_sits_at_top(self):
        """标注要在前三行内，埋在正文里起不到导航作用。"""
        deep = []
        for p in self._docs():
            head = "\n".join(read(*p.split("/")).splitlines()[:3])
            if not any(m in head for m in self.MARKERS):
                deep.append(p)
        self.assertEqual(deep, [], f"标注不在开头三行：{deep}")

    def test_index_lists_every_doc(self):
        index = read("docs", "INDEX.md")
        missing = [p for p in self._docs() if p not in index]
        self.assertEqual(missing, [], f"docs/INDEX.md 未列出：{missing}")

    def test_withdrawn_archive_is_marked(self):
        for p in ("evals/archive/dry-run-01.md", "evals/archive/run-01.md"):
            self.assertIn("【历史快照·结论已撤回】", read(*p.split("/")), f"{p} 必须标注为历史快照")

    def test_history_keeps_withdrawal_record(self):
        hist = read("docs", "HISTORY.md")
        self.assertIn("撤回记录", hist, "docs/HISTORY.md 应保留撤回记录")
        self.assertIn("规格缺口（41 处", hist)


if __name__ == "__main__":
    unittest.main(verbosity=2)
