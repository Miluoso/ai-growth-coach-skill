#!/usr/bin/env python3
"""检索脚本的测试：URL 构造合规、编码不重复、失败可被调用方感知。"""

import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import lit_search as ls  # noqa: E402


class TestQueryEncoding(unittest.TestCase):
    def test_quotes_percent_encoded_once(self):
        """裸引号不合 RFC 3986；且只能编码一次（%22 不能变成 %2522）。"""
        url = ls.build_openalex_url("retrieval practice", 5)
        self.assertIn("%22", url)
        self.assertNotIn('"', url)
        self.assertNotIn("%2522", url, "二次编码会让 OpenAlex 把 %2522 当普通字符")

    def test_phrase_wrapped_once(self):
        self.assertEqual(ls._q("spacing effect").count('"'), 2)
        self.assertEqual(ls._q('"spacing effect"').count('"'), 2)

    def test_space_encoded(self):
        self.assertNotIn(" ", ls.build_openalex_url("retrieval practice", 5))

    def test_filter_structure_preserved(self):
        url = ls.build_openalex_url("x", 5, since="2000", lang="en", oa_only=True)
        self.assertIn("type:article", url)
        self.assertIn("from_publication_date:2000-01-01", url)
        self.assertIn("language:en", url)
        self.assertIn("is_oa:true", url)
        self.assertIn(",", url.split("filter=")[1].split("&")[0])

    def test_q_is_called(self):
        """_q 曾定义了却没被调用，这类死代码会让编码 bug 悄悄回来。"""
        src = open(os.path.join(ROOT, "scripts", "lit_search.py"), encoding="utf-8").read()
        self.assertGreaterEqual(src.count("_q("), 3, "定义 1 + 调用至少 2")

    def test_recency_url_also_encoded(self):
        rows, err = None, None
        with mock.patch.object(ls, "_try") as m:
            m.return_value = ({"results": []}, None)
            ls.search_openalex_recent(7, 3, "retrieval practice")
            called = m.call_args[0][0]
        self.assertIn("%22", called)
        self.assertNotIn("%2522", called)


class TestExitCodes(unittest.TestCase):
    def _run(self, argv, sources, try_side=None):
        with mock.patch.object(sys, "argv", argv), \
             mock.patch.object(ls, "SOURCES", sources):
            if try_side is not None:
                with mock.patch.object(ls, "_try", side_effect=try_side):
                    return ls.main()
            return ls.main()

    def test_all_sources_fail_exits_1(self):
        src = {"openalex": lambda *a, **k: ([], "TimeoutError: boom")}
        with self.assertRaises(SystemExit) as cm:
            self._run(["lit_search.py", "x", "--source", "openalex"], src)
        self.assertEqual(cm.exception.code, 1)

    def test_partial_failure_exits_3(self):
        rows = [{"title": "t", "year": 2000, "venue": "v", "doi": "10.1/x",
                 "cites": 1, "source": "openalex"}]
        src = {"openalex": lambda *a, **k: (rows, None),
               "crossref": lambda *a, **k: ([], "HTTPError: 503")}
        with self.assertRaises(SystemExit) as cm:
            self._run(["lit_search.py", "x", "--source", "all"], src)
        self.assertEqual(cm.exception.code, 3)

    def test_success_returns_normally(self):
        rows = [{"title": "t", "year": 2000, "venue": "v", "doi": "10.1/x",
                 "cites": 1, "source": "openalex"}]
        src = {"openalex": lambda *a, **k: (rows, None)}
        self.assertIsNone(self._run(["lit_search.py", "x", "--source", "openalex"], src))


class TestDoiHelpers(unittest.TestCase):
    def test_doi_regex_from_markdown(self):
        text = "见 [p](https://doi.org/10.1037/0003-066X.43.8.627) 与 10.1111/j.1467-9280.2006.01693.x。"
        found = {m.group(0).rstrip(".,;)").lower() for m in ls.DOI_RE.finditer(text)}
        self.assertIn("10.1037/0003-066x.43.8.627", found)
        self.assertIn("10.1111/j.1467-9280.2006.01693.x", found)

    def test_verify_file_marks_missing(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write("10.9999/nope.0001\n")
            path = f.name
        try:
            rows, _ = ls.verify_file(path, delay=0)
        finally:
            os.unlink(path)
        self.assertTrue(rows)
        self.assertEqual(rows[0]["source"], "MISSING")


class TestSourceSelection(unittest.TestCase):
    """--source all 不能把"按日期取新"的数据源混进关键词检索。"""

    def test_all_skips_date_range_sources(self):
        captured = {}

        def fake(**kw):
            return [], None

        def make(name):
            def fn(*a, **k):
                captured.setdefault("called", []).append(name)
                return [{"title": "t", "year": 2000, "venue": "v", "doi": "10.1/x",
                         "cites": 1, "source": name}], None
            return fn

        sources = {n: make(n) for n in ("openalex", "crossref", "europepmc", "biorxiv", "medrxiv")}
        with mock.patch.object(sys, "argv", ["lit_search.py", "x", "--source", "all"]), \
             mock.patch.object(ls, "SOURCES", sources):
            ls.main()
        self.assertEqual(sorted(captured["called"]), ["crossref", "openalex"])

    def test_preprint_server_alone_requires_recent(self):
        with mock.patch.object(sys, "argv", ["lit_search.py", "x", "--source", "biorxiv"]), \
             mock.patch.object(ls, "SOURCES", {"biorxiv": lambda *a, **k: ([], None)}):
            with self.assertRaises(SystemExit) as cm:
                ls.main()
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
