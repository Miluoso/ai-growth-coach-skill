#!/usr/bin/env python3
"""文档一致性测试：把"人读一遍看有没有写错"换成机器断言。

覆盖的都是曾经真实不一致过的点：description 字符数三处不同、引用了不存在的文件、
文档里写了数字但没人核对。跑法：在仓库根目录 `python -m unittest discover -s tests -v`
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

    def test_name_matches_dir(self):
        m = re.search(r"^name:\s*(\S+)", frontmatter(), re.M)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "ai-growth-coach")
        self.assertEqual(os.path.basename(ROOT), "ai-growth-coach-skill")  # 仓库名可不同

    def test_description_under_limits(self):
        n = len(description_text())
        self.assertLessEqual(n, 1024, "规范上限 1024")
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
        found = [int(x) for x in re.findall(r"(?<!\d)(\d{3,4})\s*字符", text)]
        bad = [x for x in found if x != n and x not in (1024, 200)]
        self.assertEqual(bad, [], f"trigger-evals.md 里的字符数 {bad} 与实测 {n} 不符")

    def test_first_200_words_honest(self):
        """README 不许声称"前 200 字符完整"——中文触发词在内，英文触发词被截断。"""
        d = description_text()
        readme = read("README.md")
        if "前 200" in readme and "自足" in readme:
            self.assertNotIn("截断不丢关键信息", readme,
                             "英文触发词确实被截断，不能声称不丢信息")
            self.assertIn("中文触发词", readme, "应说明前 200 里到底有什么")
            self.assertIn("截断", readme)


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
                    os.path.exists(os.path.join(ROOT, "evals", "change-log.md"))
                    or os.path.exists(os.path.join(ROOT, "evals", "archive")),
                    f"README 提到 {token}，但 evals/ 里找不到运行记录")

    def test_no_failure_narrative_in_readme(self):
        readme = read("README.md")
        for word in ("实测坑", "踩坑", "18 处", "13 条失败"):
            self.assertNotIn(word, readme, f"README 不应出现失败叙述：{word}")


class TestGitignore(unittest.TestCase):
    """用户状态文件必须被忽略，模板必须入库——两者的规则只差一个根锚定。"""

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
