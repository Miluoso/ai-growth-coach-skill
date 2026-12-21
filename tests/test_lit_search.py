#!/usr/bin/env python3
"""检索脚本的测试：URL 构造合规、编码不重复、失败可被调用方感知。"""

import contextlib
import io
import os
import sys
import unittest
import urllib.error
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import lit_search as ls  # noqa: E402


def quiet(fn, *a, **k):
    """调用 main() 时把输出吞掉。

    为什么必须这样：Windows 控制台默认代码页不是 UTF-8，脚本里的中文输出会抛
    UnicodeEncodeError。这个异常与"检索是否可用"无关，却会让测试在 Windows 上红。
    测试只关心退出码与行为，不关心屏幕上的字。
    """
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        return fn(*a, **k)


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
                    return quiet(ls.main)
            return quiet(ls.main)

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
        """离线跑：把 verify_doi 打桩，避免测试依赖 Crossref 可用性。"""
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write("10.9999/nope.0001\n10.1037/0003-066x.43.8.627\n")
            path = f.name
        def fake_verify(doi):
            if "nonexistent" in doi or "nope" in doi:
                return None, "HTTPError: 404"
            return {"title": "t", "year": 2000, "venue": "v"}, None
        try:
            with mock.patch.object(ls, "verify_doi", side_effect=fake_verify):
                rows, note = ls.verify_file(path, delay=0)
        finally:
            os.unlink(path)
        self.assertEqual(len(rows), 2)
        self.assertTrue(any(r["source"] == "MISSING" for r in rows))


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
            quiet(ls.main)
        self.assertEqual(sorted(captured["called"]), ["crossref", "openalex"])

    def test_preprint_server_alone_requires_recent(self):
        with mock.patch.object(sys, "argv", ["lit_search.py", "x", "--source", "biorxiv"]), \
             mock.patch.object(ls, "SOURCES", {"biorxiv": lambda *a, **k: ([], None)}):
            with self.assertRaises(SystemExit) as cm:
                quiet(ls.main)
        self.assertEqual(cm.exception.code, 2)


class TestArgValidation(unittest.TestCase):
    """脏参数就地拒绝，别发给接口——否则接口报错会被读成"没有相关研究"。"""

    def _expect(self, argv, code, patch=None):
        with mock.patch.object(sys, "argv", argv):
            ctx = mock.patch.multiple(ls, **patch) if patch else None
            if ctx:
                with ctx:
                    with self.assertRaises(SystemExit) as cm:
                        quiet(ls.main)
            else:
                with self.assertRaises(SystemExit) as cm:
                    quiet(ls.main)
        self.assertEqual(cm.exception.code, code, f"{argv} 期望退出 {code}")

    def test_empty_query(self):
        self._expect(["lit_search.py", ""], 2)

    def test_whitespace_query(self):
        self._expect(["lit_search.py", "   "], 2)

    def test_limit_zero(self):
        self._expect(["lit_search.py", "x", "--limit", "0"], 2)

    def test_limit_negative(self):
        self._expect(["lit_search.py", "x", "--limit", "-3"], 2)

    def test_since_not_year(self):
        self._expect(["lit_search.py", "x", "--since", "abc"], 2)

    def test_recent_zero(self):
        self._expect(["lit_search.py", "--recent", "0"], 2)

    def test_snowball_without_result(self):
        with mock.patch.object(sys, "argv", ["lit_search.py", "--snowball", "nothing"]), \
             mock.patch.object(ls, "snowball", return_value=([], "HTTPError: 503")):
            with self.assertRaises(SystemExit) as cm:
                quiet(ls.main)
        self.assertEqual(cm.exception.code, 1)

    def test_verify_file_missing(self):
        self._expect(["lit_search.py", "--verify-file", "no-such-file.md"], 2)

    def test_issn_without_result(self):
        with mock.patch.object(sys, "argv", ["lit_search.py", "--journal-issn", "nope"]), \
             mock.patch.object(ls, "journal_by_issn", return_value=([], "HTTPError: 500")):
            with self.assertRaises(SystemExit) as cm:
                quiet(ls.main)
        self.assertEqual(cm.exception.code, 1)


class TestRateLimitMessage(unittest.TestCase):
    """429 必须被说成限流，不能被当成"查无此文"。"""

    def test_429_message_mentions_limit(self):
        import urllib.error
        err = urllib.error.HTTPError("http://x", 429, "Too Many Requests", {"Retry-After": "30"}, None)
        with mock.patch.object(ls, "_get", side_effect=err):
            data, msg = ls._try("http://x")
        self.assertIsNone(data)
        self.assertIn("限流", msg)
        self.assertIn("429", msg)


class TestTLSDefaults(unittest.TestCase):
    """检索结果是"不许编造证据"的输入源。默认放行未校验的 TLS 连接，
    等于把可能的中间人内容当文献——默认必须严格，降级只能是显式动作。"""

    def _fake_urlopen(self, fail_times):
        calls = {"n": 0}

        class Resp:
            def read(self_inner):
                return b'{"ok": 1}'

            def __enter__(self_inner):
                return self_inner

            def __exit__(self_inner, *a):
                return False

        def fake(req, timeout=None, context=None):
            calls["n"] += 1
            if calls["n"] <= fail_times:
                raise urllib.error.URLError("CERTIFICATE_VERIFY_FAILED: unable to get local issuer")
            calls["unverified"] = context is not None
            return Resp()

        return fake, calls

    def test_default_rejects_unverified_certificate(self):
        fake, calls = self._fake_urlopen(fail_times=99)
        with mock.patch.object(ls, "INSECURE", False), \
             mock.patch.object(ls.urllib.request, "urlopen", side_effect=fake):
            with self.assertRaises(urllib.error.URLError):
                ls._get("https://api.openalex.org/works?search=x")
        self.assertEqual(calls["n"], 1, "默认不得对证书错误做第二次尝试")

    def test_insecure_flag_enables_single_retry(self):
        fake, calls = self._fake_urlopen(fail_times=1)
        with mock.patch.object(ls, "INSECURE", True), \
             mock.patch.object(ls.urllib.request, "urlopen", side_effect=fake):
            data = ls._get("https://api.openalex.org/works?search=x")
        self.assertEqual(data, {"ok": 1})
        self.assertEqual(calls["n"], 2)
        self.assertTrue(calls.get("unverified"), "降级时必须使用未校验上下文")

    def test_other_network_errors_never_downgrade(self):
        def fake(req, timeout=None, context=None):
            raise urllib.error.URLError("Connection refused")

        with mock.patch.object(ls, "INSECURE", True), \
             mock.patch.object(ls.urllib.request, "urlopen", side_effect=fake):
            with self.assertRaises(urllib.error.URLError):
                ls._get("https://api.openalex.org/works?search=x")

    def test_insecure_is_documented_in_cli(self):
        """降级必须是显式动作：命令行里得有这个开关，且帮助文本要说明风险。"""
        import subprocess
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "lit_search.py"), "--help"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        self.assertEqual(r.returncode, 0)
        self.assertIn("--insecure", r.stdout)
        self.assertIn("可能被篡改", r.stdout)


class TestUserAgent(unittest.TestCase):
    """请求头不许留占位符。公开分发的脚本里写 contact: user，上游日志里是无效联系方式；
    而且它出现在每个请求里，属于对外可见的东西。"""

    def test_default_ua_has_no_placeholder(self):
        with mock.patch.object(ls, "CONTACT", ""):
            ua = ls.user_agent()
        self.assertNotIn("contact: user", ua)
        self.assertNotIn("mailto", ua)
        self.assertIn("github.com/Miluoso/ai-growth-coach-skill", ua)

    def test_ua_with_contact(self):
        with mock.patch.object(ls, "CONTACT", "someone@example.com"):
            ua = ls.user_agent()
        self.assertIn("mailto:someone@example.com", ua)

    def test_openalex_mailto_only_when_contact(self):
        self.assertNotIn("mailto", ls.build_openalex_url("x", 3))
        url = ls.build_openalex_url("x", 3, contact="a@b.co")
        self.assertIn("mailto=a%40b.co", url)

    def test_no_placeholder_left_in_script(self):
        text = open(os.path.join(ROOT, "scripts", "lit_search.py"), encoding="utf-8").read()
        self.assertNotIn("contact: user", text)


class TestWindowsConsoleEncoding(unittest.TestCase):
    """Windows 控制台代码页不是 UTF-8。脚本输出含中文与 ❌/⚠，
    不修正编码就会抛 UnicodeEncodeError，用户看到的是崩，不是结果。"""

    def _run(self, args, encoding):
        import subprocess
        env = dict(os.environ, PYTHONIOENCODING=encoding)
        return subprocess.run([sys.executable] + args, cwd=ROOT,
                              capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=env, timeout=120)

    def test_lit_help_under_cp1252(self):
        r = self._run(["scripts/lit_search.py", "--help"], "cp1252")
        self.assertEqual(r.returncode, 0, r.stderr[:300])
        self.assertNotIn("UnicodeEncodeError", r.stderr)

    def test_check_progress_under_cp1252(self):
        r = self._run(["scripts/check_progress.py", "templates/progress.md", "--template"], "cp1252")
        self.assertEqual(r.returncode, 0, r.stderr[:300])
        self.assertNotIn("UnicodeEncodeError", r.stderr)
        self.assertIn("通过", r.stdout)

    def test_empty_query_message_under_cp1252(self):
        r = self._run(["scripts/lit_search.py", ""], "cp1252")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("UnicodeEncodeError", r.stderr)


class TestSeedResolution(unittest.TestCase):
    """雪球种子必须校验：OpenAlex 对任意查询词都会返回一条「最像」的论文。

    修复前 `--snowball "zzzz-not-exist-9999"` 会静默解析成一篇纳米科学论文，返回 20 条
    无关记录、退出码 0——垃圾输入看起来像成功。
    """

    FAKE_GARBAGE = {"results": [{"title": "In quest of a systematic framework for unifying and defining nanoscience"}]}

    def test_garbage_seed_is_rejected(self):
        with mock.patch.object(ls, "_try", return_value=(self.FAKE_GARBAGE, None)):
            seed, err = ls._resolve_seed("zzzz-not-exist-9999")
        self.assertIsNone(seed)
        self.assertIn("种子没解析到", err)

    def test_matching_title_seed_passes(self):
        fake = {"results": [{"title": "Your Brain on ChatGPT: Accumulation of Cognitive Debt"}]}
        with mock.patch.object(ls, "_try", return_value=(fake, None)):
            seed, err = ls._resolve_seed("Your Brain on ChatGPT")
        self.assertIsNotNone(seed)
        self.assertIsNone(err)

    def test_snowball_returns_error_for_garbage(self):
        with mock.patch.object(ls, "_try", return_value=(self.FAKE_GARBAGE, None)):
            rows, err = ls.snowball("zzzz-not-exist-9999", 5)
        self.assertEqual(rows, [])
        self.assertIn("种子没解析到", err)


if __name__ == "__main__":
    unittest.main(verbosity=2)
