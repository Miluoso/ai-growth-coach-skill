#!/usr/bin/env python3
"""lit_search.py — 文献检索与核验小工具（零依赖，只用标准库）

为什么需要这个脚本：让 LLM"凭记忆找论文"会生成看起来专业的假引用。
这个脚本把"找"这件事交给真实索引库，你只负责判断和复述。

三个子命令：

  1) 检索（默认）
       python lit_search.py "spacing effect" --since 2000 --limit 10
       python lit_search.py "间隔效应" --lang zh --limit 10
       python lit_search.py "metacognition" --source pubmed --limit 5

  2) 核验一条引用是否存在（防幻觉的最后一关）
       python lit_search.py --verify 10.1037/0003-066X.43.8.627

  3) 列某本期刊的目录（中文期刊走 ISSN，因为标题常被英文化）
       python lit_search.py --journal-issn 0439-755X --limit 10

数据源与实测特性（2026-12 实测）：
  openalex  覆盖最广、支持引号短语、免费无 key（有共享日额度）；**主发现源**
  crossref  元数据权威、DOI 核验首选；**话题检索很差**（忽略引号、按被引排序），只用来核验与按 ISSN 列目录
  europepmc 生物医学 + 部分预印本，开放全文标注好
  pubmed    生物医学权威，但排序参数需用 pub_sort=pub_date
  arxiv     物理/CS/数学预印本；本机网络经常 429 或超时，失败时要降级

用法原则（写死在提示里，别绕过）：
  - 话题检索用引号包裹短语，否则会被拆词，返回看似权威的垃圾
  - 加 type:article 过滤，否则会混进数据集、会议海报、未来日期的条目
  - 任何一条进入记忆库前，先 --verify 一次 DOI
"""

import argparse
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO_URL = "https://github.com/Miluoso/ai-growth-coach-skill"
# 公开分发的技能里不硬编码作者邮箱：请求头里的联系方式必须是真实可用的，占位写法等于没写。
# 要进 OpenAlex / Crossref 的 polite pool，设 LIT_SEARCH_CONTACT=你的邮箱，或传 --contact。
CONTACT = os.environ.get("LIT_SEARCH_CONTACT", "").strip()


def user_agent():
    """请求头里的联系方式：默认只给仓库地址，设了邮箱才带 mailto。"""
    if CONTACT:
        return f"lit-search/1.0 (mailto:{CONTACT}; +{REPO_URL})"
    return f"lit-search/1.0 (+{REPO_URL})"
TIMEOUT = 20
# Windows 控制台默认代码页不是 UTF-8（英文系统为 cp1252），本脚本输出含中文与 ❌/⚠，
# 直接用默认编码打印会抛 UnicodeEncodeError，看上去像"脚本坏了"。这里强制 UTF-8。
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

# 默认校验证书。检索结果是"不许编造证据"这条红线的输入源，默认接受未校验的返回
# 等于把中间人篡改的内容当成文献。企业代理拦截时用 --insecure 或环境变量显式降级。
INSECURE = os.environ.get("LIT_SEARCH_INSECURE", "").strip().lower() in ("1", "true", "yes")


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent(), "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.URLError as e:
        # 只有显式降级（--insecure / 环境变量）时才跳过证书校验，其它情况一律原样抛出
        if not (INSECURE and "CERTIFICATE_VERIFY_FAILED" in str(e)):
            raise
        print(f"⚠ 已跳过 TLS 校验：{urllib.parse.urlparse(url).netloc} 的返回内容未经校验，可能被篡改；只用于企业代理下的临时排障", file=sys.stderr)
        ctx = ssl._create_unverified_context()  # noqa: S323 - 需用户显式 --insecure 才到这里
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
            return json.loads(r.read().decode("utf-8", "replace"))


def _try(url, retries=0):
    """网络失败降级。429 明确标注为限流，避免被当成"没有相关研究"。"""
    last = None
    for i in range(retries + 1):
        try:
            return _get(url), None
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = e.headers.get("Retry-After") if e.headers else None
                last = f"被限流（HTTP 429），等 {wait or '60'} 秒再试，或把 --limit 调小"
            elif e.code == 400:
                last = "请求被拒（HTTP 400）：参数不合规，检查检索词与过滤条件"
            else:
                last = f"HTTPError: {e.code}"
            if i < retries:
                time.sleep(3)
        except Exception as e:  # noqa: BLE001 - 网络错误必须降级而不是崩
            last = f"{type(e).__name__}: {e}"
            if i < retries:
                time.sleep(2)
    return None, last


def _q(s):
    """把检索词变成带引号的短语（OpenAlex 用 "..." 表示短语）。

    **只负责加引号，不负责百分号编码**——编码统一交给 urlencode(safe=":,")，
    否则会二次编码（%22 → %2522），OpenAlex 会把 %2522 当成普通字符，检索退化成拆词。
    """
    s = s.strip()
    if not (s.startswith('"') and s.endswith('"')):
        s = f'"{s}"'
    return s


# ---------------- 各数据源 ----------------

def build_openalex_url(query, limit, since=None, until=None, lang=None, oa_only=False, contact=None):
    """纯函数：给定参数返回 OpenAlex 检索 URL。抽出来是为了能被单测覆盖。

    contact 为邮箱时带上 mailto（OpenAlex polite pool）；不传就不带，URL 与旧行为一致。
    """
    filters = [f"title_and_abstract.search:{_q(query)}", "type:article"]
    if since:
        filters.append(f"from_publication_date:{since}-01-01")
    if until:
        filters.append(f"to_publication_date:{until}-12-31")
    if lang:
        filters.append(f"language:{lang}")
    if oa_only:
        filters.append("is_oa:true")
    params = {
        "filter": ",".join(filters),
        "sort": "cited_by_count:desc",
        "per-page": limit,
        "select": "title,publication_year,doi,cited_by_count,language,primary_location",
    }
    if contact:
        params["mailto"] = contact
    return "https://api.openalex.org/works?" + urllib.parse.urlencode(params, safe=":,")


def search_openalex(query, limit, since, until, lang, oa_only):
    url = build_openalex_url(query, limit, since, until, lang, oa_only, contact=CONTACT)
    data, err = _try(url, retries=1)   # 5xx 多为上游抖动，重试一次
    if err:
        return [], err
    out = []
    for w in data.get("results", []):
        loc = w.get("primary_location") or {}
        src = (loc.get("source") or {}).get("display_name")
        out.append({
            "title": w.get("title"),
            "year": w.get("publication_year"),
            "venue": src,
            "doi": (w.get("doi") or "").replace("https://doi.org/", "") or None,
            "cites": w.get("cited_by_count"),
            "lang": w.get("language"),
            "oa": loc.get("is_oa"),
            "has_abstract": bool(w.get("abstract_inverted_index")),
            "source": "openalex",
        })
    return out, None


def search_crossref(query, limit, since, until):
    """Crossref 只做补充：它的相关性排序很差，别拿它当发现工具"""
    params = {"query.bibliographic": query, "rows": limit,
              "select": "title,container-title,issued,DOI,is-referenced-by-count,author"}
    if since or until:
        f = []
        if since:
            f.append(f"from-pub-date:{since}-01-01")
        if until:
            f.append(f"until-pub-date:{until}-12-31")
        params["filter"] = ",".join(f)
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(params)
    data, err = _try(url)
    if err:
        return [], err
    out = []
    for it in data.get("message", {}).get("items", []):
        auth = it.get("author") or []
        first = ""
        if auth:
            first = (auth[0].get("family") or auth[0].get("name") or "")
        out.append({
            "title": (it.get("title") or [""])[0],
            "year": ((it.get("issued", {}).get("date-parts") or [[None]])[0] or [None])[0],
            "venue": (it.get("container-title") or [""])[0],
            "doi": it.get("DOI"),
            "cites": it.get("is-referenced-by-count"),
            "first_author": first,
            "source": "crossref",
        })
    return out, None


def search_europepmc(query, limit, since, until):
    # 必须加引号：Europe PMC 的自由文本是 AND 拆词，不加引号会返回一堆高被引但无关的论文
    q = query if query.startswith('"') else f'"{query}"'
    if since:
        q += f" AND (FIRST_PDATE:[{since}-01-01 TO 2100-01-01])"
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
           + urllib.parse.urlencode({"query": q, "format": "json", "pageSize": limit,
                                     "resultType": "lite"}))
    data, err = _try(url, retries=2)
    if err:
        return [], err
    out = []
    for it in data.get("resultList", {}).get("result", []):
        out.append({
            "title": it.get("title"),
            "year": it.get("pubYear"),
            "venue": it.get("journalTitle"),
            "doi": it.get("doi"),
            "cites": it.get("citedByCount"),
            "pmid": it.get("pmid"),
            "oa": it.get("isOpenAccess") == "Y",
            "source": "europepmc",
        })
    return out, None


def search_pubmed(query, limit, since):
    term = query + (f" AND {since}/01/01:3000[dp]" if since else "")
    url = ("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"
           + urllib.parse.urlencode({"db": "pubmed", "term": term, "retmax": limit,
                                     "retmode": "json", "sort": "pub_date"}))
    data, err = _try(url)
    if err:
        return [], err
    ids = data.get("esearchresult", {}).get("idlist", [])
    if not ids:
        return [], None
    surl = ("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?"
            + urllib.parse.urlencode({"db": "pubmed", "id": ",".join(ids), "retmode": "json"}))
    sdata, serr = _try(surl)
    if serr:
        return [{"pmid": i, "source": "pubmed"} for i in ids], None
    out = []
    for i in ids:
        rec = sdata.get("result", {}).get(i, {})
        doi = next((x.get("value") for x in rec.get("articleids", []) if x.get("idtype") == "doi"), None)
        out.append({
            "title": rec.get("title"),
            "year": (rec.get("pubdate") or "")[:4] or None,
            "venue": rec.get("fulljournalname"),
            "doi": doi,
            "pmid": i,
            "source": "pubmed",
        })
    return out, None


def search_arxiv(query, limit, sort_date=False):
    params = {"search_query": query if any(c in query for c in ":") else f'all:"{query}"',
              "max_results": limit}
    if sort_date:
        params.update({"sortBy": "submittedDate", "sortOrder": "descending"})
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            xml = r.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return [], f"{type(e).__name__}: {e}（arXiv 常限流，改用 openalex 或 web_search site:arxiv.org）"
    import re
    out = []
    for entry in re.findall(r"<entry>(.*?)</entry>", xml, re.S)[:limit]:
        t = re.search(r"<title>(.*?)</title>", entry, re.S)
        d = re.search(r"<published>(.*?)</published>", entry)
        idm = re.search(r"<id>(.*?)</id>", entry)
        out.append({
            "title": " ".join(t.group(1).split()) if t else None,
            "year": d.group(1)[:4] if d else None,
            "venue": "arXiv",
            "doi": None,
            "url": idm.group(1) if idm else None,
            "source": "arxiv",
        })
    return out, None


def search_preprint_server(server, start, end, limit, category=None):
    """bioRxiv / medRxiv：按日期区间取最新预印本（这两个库是"最新"最靠谱的来源之一）"""
    url = f"https://api.{server}.org/details/{server}/{start}/{end}/0"
    data, err = _try(url)
    if err:
        return [], err
    msg = (data.get("messages") or [{}])[0]
    items = data.get("collection", [])
    if category:
        items = [x for x in items if category.lower() in (x.get("category") or "").lower()]
    out = []
    for it in items[:limit]:
        out.append({
            "title": it.get("title"),
            "year": (it.get("date") or "")[:4] or None,
            "venue": f"{server}（{it.get('category')}）",
            "doi": it.get("doi"),
            "date": it.get("date"),
            "cites": None,
            "source": server,
        })
    if msg.get("count_new_papers"):
        out.insert(0, {"title": f"— 该区间共 {msg.get('count_new_papers')} 篇新预印本，下列为前 {len(out)} 条 —",
                       "year": None, "venue": "", "doi": None, "source": server})
    return out, None


def search_openalex_recent(days, limit, query=None):
    """OpenAlex 查新：按出版日期窗口取最新，全学科通用"""
    from datetime import date, timedelta
    end = date.today()
    start = end - timedelta(days=days)
    filters = [f"from_publication_date:{start.isoformat()}",
               f"to_publication_date:{end.isoformat()}",
               "type:article"]
    if query:
        filters.insert(0, f"title_and_abstract.search:{_q(query)}")
    params = {"filter": ",".join(filters),
              "sort": "publication_date:desc",
              "per-page": limit,
              "select": "title,publication_date,doi,primary_location"}
    if CONTACT:
        params["mailto"] = CONTACT
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params, safe=":,")
    data, err = _try(url)
    if err:
        return [], err
    out = []
    for w in data.get("results", []):
        loc = w.get("primary_location") or {}
        out.append({
            "title": w.get("title"),
            "year": (w.get("publication_date") or "")[:4] or None,
            "venue": (loc.get("source") or {}).get("display_name"),
            "doi": (w.get("doi") or "").replace("https://doi.org/", "") or None,
            "date": w.get("publication_date"),
            "cites": None,
            "source": "openalex-new",
        })
    return out, None


SOURCES = {
    "openalex": search_openalex,
    "crossref": search_crossref,
    "europepmc": search_europepmc,
    "pubmed": search_pubmed,
    "arxiv": search_arxiv,
    "biorxiv": None,
    "medrxiv": None,
}


# ---------------- 核验与期刊目录 ----------------

def verify_doi(doi):
    doi = doi.replace("https://doi.org/", "").strip()
    url = f"https://api.crossref.org/works/{urllib.parse.quote(doi)}"
    data, err = _try(url)
    if err:
        return None, f"{err}（Crossref 查不到 → 这个 DOI 很可能不存在，别引用）"
    m = data.get("message", {})
    auth = m.get("author") or []
    names = ", ".join(
        f"{a.get('family','')} {(a.get('given','') or '')[:1]}".strip() for a in auth[:6]
    )
    return {
        "title": (m.get("title") or [""])[0],
        "authors": names + (" et al." if len(auth) > 6 else ""),
        "year": ((m.get("issued", {}).get("date-parts") or [[None]])[0] or [None])[0],
        "venue": (m.get("container-title") or [""])[0],
        "volume": m.get("volume"),
        "issue": m.get("issue"),
        "page": m.get("page"),
        "doi": m.get("DOI"),
        "type": m.get("type"),
        "publisher": m.get("publisher"),
    }, None


def journal_by_issn(issn, limit):
    url = ("https://api.crossref.org/works?"
           + urllib.parse.urlencode({"filter": f"issn:{issn}", "rows": limit,
                                     "select": "title,container-title,issued,DOI,author"}))
    data, err = _try(url)
    if err:
        return [], err
    out = []
    for it in data.get("message", {}).get("items", []):
        out.append({
            "title": (it.get("title") or [""])[0],
            "year": ((it.get("issued", {}).get("date-parts") or [[None]])[0] or [None])[0],
            "venue": (it.get("container-title") or [""])[0],
            "doi": it.get("DOI"),
            "source": "crossref-issn",
        })
    return out, None


# ---------------- 引文雪球（前向 + 后向） ----------------

def _oa_row(w, source):
    return {
        "title": w.get("title") or "",
        "year": w.get("publication_year"),
        "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "",
        "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
        "cites": w.get("cited_by_count"),
        "source": source,
    }


def _title_hit(query, title):
    """标题检索只取 1 条时必须校验，否则垃圾词会静默匹配到无关论文。

    规则：查询词（去停用词）里至少 60% 出现在标题中，且至少命中 1 个词。
    """
    stop = {"the", "of", "a", "an", "and", "in", "on", "for", "to", "with", "is"}
    q = [w for w in re.findall(r"[0-9a-z\u4e00-\u9fff]+", (query or "").lower()) if w not in stop]
    if not q:
        return False
    t = (title or "").lower()
    hit = sum(1 for w in q if w in t)
    need = max(1, (len(q) * 6 + 9) // 10)  # ceil(0.6 * n)
    return hit >= need


def _resolve_seed(arg):
    """DOI / OpenAlex ID / 标题 → OpenAlex work 对象"""
    a = arg.strip()
    if a.lower().startswith("https://doi.org/"):
        a = a[16:]
    if "/" in a and not a.startswith("W"):
        url = "https://api.openalex.org/works/doi:" + urllib.parse.quote(a, safe="")
    elif a.upper().startswith("W"):
        url = "https://api.openalex.org/works/" + a.upper()
    else:
        url = ("https://api.openalex.org/works?" + urllib.parse.urlencode({
            "search": a, "per_page": 1, "filter": "type:article"}))
        data, err = _try(url)
        if err:
            return None, err
        res = data.get("results") or []
        if not res:
            return None, f"标题没匹配到：{a}"
        title = res[0].get("title") or res[0].get("display_name") or ""
        if not _title_hit(a, title):
            return None, (f"种子没解析到：标题检索返回的是「{title[:60]}」，与输入「{a[:60]}」不符；"
                          f"请改用 DOI 或 OpenAlex ID")
        return res[0], None
    data, err = _try(url)
    if err:
        return None, f"{err}（DOI 不在 OpenAlex？先 --verify 确认它存在）"
    return data, None


def snowball(seed_arg, limit, direction="both", depth=1):
    """前向：谁引用了它；后向：它引用了谁。这是关键词检索覆盖不到的那部分。"""
    seed, err = _resolve_seed(seed_arg)
    if err:
        return [], err
    rows, notes = [], []
    seed_id = (seed.get("id") or "").rsplit("/", 1)[-1]
    notes.append(f"种子：{seed.get('title','')}（{seed.get('publication_year')}，被引 {seed.get('cited_by_count')}）")

    def collect_fwd(wid, n):
        url = ("https://api.openalex.org/works?" + urllib.parse.urlencode({
            "filter": f"cites:{wid}", "per_page": n,
            "sort": "cited_by_count:desc"}))
        data, e = _try(url)
        if e:
            notes.append(f"前向失败：{e}")
            return []
        return [_oa_row(w, "cited-by") for w in data.get("results", [])]

    def collect_back(w, n):
        ids = [i.rsplit("/", 1)[-1] for i in (w.get("referenced_works") or [])][:max(n, 1)]
        if not ids:
            notes.append("这条记录没有参考文献字段（OpenAlex 未解析）")
            return []
        url = ("https://api.openalex.org/works?" + urllib.parse.urlencode({
            "filter": "openalex_id:" + "|".join(ids), "per_page": len(ids)}))
        data, e = _try(url)
        if e:
            notes.append(f"后向失败：{e}")
            return []
        return [_oa_row(x, "references") for x in data.get("results", [])]

    if direction in ("both", "fwd"):
        rows.extend(collect_fwd(seed_id, limit))
    if direction in ("both", "back"):
        rows.extend(collect_back(seed, limit))

    if depth >= 2:
        hop = [r for r in rows if r.get("source") == "cited-by"][:3]
        for r in hop:
            _, e = _resolve_seed(r["doi"] or "")
            if e:
                continue
            s2 = _resolve_seed(r["doi"])
            if s2[0]:
                sid = (s2[0].get("id") or "").rsplit("/", 1)[-1]
                for x in collect_fwd(sid, max(limit // 2, 3)):
                    x["source"] = "cited-by-2hop"
                    rows.append(x)

    return rows, "；".join(notes)



# ---------------- 批量核验（年度复核用） ----------------

DOI_RE = re.compile(r"10\.\d{4,9}/[-._;()/:a-zA-Z0-9]+")


def verify_file(path, delay=1.0):
    """从一个文件里抽出所有 DOI 逐个核验：查撤稿前先确认它们还都存在。"""
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError as e:
        return None, f"读不到 {path}：{e}"
    dois = []
    for m in DOI_RE.finditer(text):
        d = m.group(0).rstrip(".,;)").lower()
        if d not in dois:
            dois.append(d)
    results = []
    for i, d in enumerate(dois, 1):
        info, err = verify_doi(d)
        results.append({
            "doi": d,
            "title": (info or {}).get("title", "") if not err else "",
            "year": (info or {}).get("year", "") if not err else "",
            "venue": (info or {}).get("venue", "") if not err else "",
            "cites": None,
            "source": "OK" if not err else "MISSING",
        })
        if i < len(dois):
            time.sleep(delay)  # Crossref 礼貌间隔
    return results, f"{path}：抽出 {len(dois)} 个 DOI"


# ---------------- 输出 ----------------

def evidence_hint(year, cites, venue):
    """给一个粗糙的证据强度提示——只是为了提醒你别把综述当 RCT"""
    v = (venue or "").lower()
    if any(k in v for k in ("meta-analysis", "review", "psychological bulletin",
                            "psychological science in the public interest")):
        return "可能综述/元分析→先看它引了什么"
    if cites and cites > 500:
        return "高被引→经典，但注意是否已过时"
    if year and int(year) >= 2024:
        return "新→查是否预印本、是否已被复制"
    return "需自行判断设计"


def print_table(rows, query=None):
    if not rows:
        print("（无结果。常见原因：短语没加引号、领域词不对、或该源覆盖不到这个领域）")
        return
    print(f"\n查询：{query or '-'}　共 {len(rows)} 条\n")
    print("| # | 标题 | 年 | 期刊/来源 | DOI | 被引 | 来源 | 提示 |")
    print("|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        title = (r.get("title") or "").replace("|", "/")[:90]
        print("| {i} | {t} | {y} | {v} | {d} | {c} | {s} | {h} |".format(
            i=i, t=title, y=r.get("year") or "-",
            v=(r.get("venue") or "-")[:34],
            d=r.get("doi") or "-",
            c=r.get("cites") if r.get("cites") is not None else "-",
            s=r.get("source"),
            h=evidence_hint(r.get("year"), r.get("cites"), r.get("venue")),
        ))
    print("\n⚠ 下一步（不许跳）：挑 1–2 条 **--verify 它的 DOI**，再去读摘要。")
    print("  被引高 ≠ 结论对；新 ≠ 可靠。表里所有信息都可能错，只有你核过的那条算数。")


def main():
    global INSECURE, CONTACT
    p = argparse.ArgumentParser(description="文献检索与核验（零依赖）")
    p.add_argument("query", nargs="?", help="检索词。短语请整体加引号：'\"spacing effect\"'")
    p.add_argument("--source", default="openalex",
                   choices=list(SOURCES.keys()) + ["all"], help="数据源，默认 openalex")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--since", help="起始年，如 2000")
    p.add_argument("--until", help="截止年")
    p.add_argument("--lang", help="语言过滤，如 zh / en")
    p.add_argument("--oa-only", action="store_true", help="只要开放获取")
    p.add_argument("--verify", metavar="DOI", help="核验一个 DOI 是否真实存在")
    p.add_argument("--journal-issn", metavar="ISSN", help="按 ISSN 列期刊目录（中文期刊用这个）")
    p.add_argument("--recent", type=int, metavar="DAYS", help="只看最近 N 天的新论文（配合 --baseline 使用）")
    p.add_argument("--baseline", default=None,
                   help="查新时用：openalex(全学科) / arxiv(CS物理数学) / biorxiv / medrxiv")
    p.add_argument("--snowball", metavar="SEED",
                   help="引文雪球：种子可以是 DOI / OpenAlex ID(W...) / 标题。配合 --direction --depth")
    p.add_argument("--direction", default="both", choices=["both", "fwd", "back"],
                   help="fwd=谁引用了它  back=它引用了谁  默认 both")
    p.add_argument("--depth", type=int, default=1, choices=[1, 2],
                   help="2 = 再往下跳一层（前向结果的前 3 条各展开一次）")
    p.add_argument("--verify-file", metavar="PATH",
                   help="从一个文件里抽出所有 DOI 逐个核验（年度复核 evidence.md 用）")
    p.add_argument("--contact", metavar="EMAIL",
                   help="上游 polite pool 用的联系邮箱（也可设 LIT_SEARCH_CONTACT）；不填则只带仓库地址")
    p.add_argument("--insecure", action="store_true",
                   help="跳过 TLS 证书校验。仅在代理/杀软拦截证书时临时用——此时结果可能被篡改，不可直接写进记忆库")
    a = p.parse_args()

    if a.contact:
        CONTACT = a.contact.strip()
    if a.insecure:
        INSECURE = True

    def bad(msg):
        print(f"❌ {msg}", file=sys.stderr)
        sys.exit(2)

    # 参数校验：不合格就地拒绝，别让接口替我们报错（会被误读成"没有结果"）
    if a.query is not None and not a.query.strip():
        bad("检索词为空。要给一个词或短语，例如 \"retrieval practice\"")
    if a.limit < 1:
        bad(f"--limit 必须是正整数，收到 {a.limit}")
    if a.since and not re.fullmatch(r"\d{4}", a.since):
        bad(f"--since 要四位年份，收到 {a.since}")
    if a.until and not re.fullmatch(r"\d{4}", a.until):
        bad(f"--until 要四位年份，收到 {a.until}")
    if a.recent is not None and a.recent < 1:
        bad(f"--recent 至少 1 天，收到 {a.recent}")

    if a.verify:
        info, err = verify_doi(a.verify)
        if err:
            print(f"❌ {err}")
            sys.exit(1)
        print("✅ DOI 存在。核对下列信息是否与你要引用的说法一致：\n")
        for k, v in info.items():
            print(f"  {k:10} {v}")
        print("\n注意：'DOI 存在'只证明这篇论文存在，**不证明它支持你要引的那句话**。摘要要自己读。")
        return

    if a.snowball:
        rows, note = snowball(a.snowball, a.limit, a.direction, a.depth)
        if not rows:
            print(f"❌ 雪球没结果：{note}", file=sys.stderr)
            sys.exit(1)
        if note and note.startswith(("标题", "HTTP", "网络", "连接", "URL")):
            print(f"⚠ {note}")
        elif note:
            print(f"ℹ {note}")
        print_table(rows, f"引文雪球 · {a.direction} · depth {a.depth}")
        print("  前向（cited-by）= 谁引用了它，用来找后续验证与反驳；后向（references）= 它引用了谁，用来找源头。")
        print("  引文网络覆盖不到完全不引用它的平行研究——那部分仍要靠关键词检索。")
        return

    if a.verify_file:
        rows, note = verify_file(a.verify_file)
        if note and note.startswith("读不到"):
            print(f"❌ {note}", file=sys.stderr)
            sys.exit(2)
        if note:
            print(f"ℹ {note}")
        if not rows:
            print("⚠ 这个文件里没有 DOI（检查格式：10.xxxx/yyyy）")
            sys.exit(1)
        ok = sum(1 for r in rows if r["source"] == "OK")
        print_table(rows, "批量核验")
        print(f"  存在 {ok} / 共 {len(rows)}")
        miss = [r["doi"] for r in rows if r["source"] != "OK"]
        if miss:
            print("  ⚠ Crossref 查不到（可能撤稿、DOI 变更、或本就写错）：")
            for d in miss:
                print(f"    - {d}")
        print("  下一步：把存在的 DOI 逐个丢进 Retraction Watch 数据库查撤稿。")
        print("  数据源：http://api.labs.crossref.org/data/retractionwatch （每日更新的 CSV）")
        return

    if a.recent:
        from datetime import date, timedelta
        end = date.today()
        start = end - timedelta(days=a.recent)
        base = a.baseline or "openalex"
        if base in ("biorxiv", "medrxiv"):
            rows, err = search_preprint_server(base, start.isoformat(), end.isoformat(),
                                               a.limit, category=a.query)
            q = f"{base} 近 {a.recent} 天" + (f" / 分类 {a.query}" if a.query else "")
        elif base == "arxiv":
            rows, err = search_arxiv(a.query or "cat:cs.CL", a.limit, sort_date=True)
            q = f"arXiv 最新（{a.query or 'cs.CL'}）"
        else:
            rows, err = search_openalex_recent(a.recent, a.limit, a.query)
            q = f"OpenAlex 近 {a.recent} 天新增" + (f" / {a.query}" if a.query else "")
        if err:
            print(f"⚠ {err}")
        print_table(rows, q)
        return

    if a.journal_issn:
        rows, err = journal_by_issn(a.journal_issn, a.limit)
        if err:
            print(f"⚠ {err}")
        print_table(rows, f"ISSN {a.journal_issn}")
        if not rows:
            sys.exit(1)
        return

    if not a.query:
        p.print_help()
        sys.exit(2)

    q = a.query
    # 不参与 --source all 自动合并的三类源：
    #  europepmc —— 短语约束弱（会拆词、默认时间倒序）
    #  biorxiv / medrxiv —— 只提供按日期区间取新，没有关键词检索；要用 --recent
    SKIP_IN_ALL = {"europepmc", "biorxiv", "medrxiv"}
    targets = ([x for x in SOURCES if x not in SKIP_IN_ALL]
               if a.source == "all" else [a.source])
    if a.source in ("biorxiv", "medrxiv") and not a.recent:
        print(f"⚠ {a.source} 只支持按日期取新：改用 --recent N --baseline {a.source}", file=sys.stderr)
        sys.exit(2)
    allrows, errors = [], []
    for s in targets:
        fn = SOURCES[s]
        try:
            if s in ("openalex",):
                rows, err = fn(q, a.limit, a.since, a.until, a.lang, a.oa_only)
            elif s in ("crossref",):
                rows, err = fn(q, a.limit, a.since, a.until)
            elif s == "europepmc":
                rows, err = fn(q, a.limit, a.since, a.until)
            elif s == "pubmed":
                rows, err = fn(q, a.limit, a.since)
            else:
                rows, err = fn(q, a.limit)
        except TypeError:
            rows, err = [], f"{s}: 参数不匹配（内部错误）"
        if err:
            errors.append(f"{s}: {err}")
        allrows.extend(rows)

    for e in errors:
        print(f"⚠ 数据源失败 → {e}")
    print_table(allrows[: max(a.limit, len(allrows))], q)

    # 退出码必须能反映失败：CI 或 Agent 调用时不能"全失败还返回成功"
    if not allrows and errors:
        print("❌ 所有数据源都失败了。这不是'没结果'，是这回没查成——别把它当成'没有相关研究'。",
              file=sys.stderr)
        if any("503" in e or "500" in e for e in errors):
            print("   上游返回 5xx（服务端故障，非本地问题）。可换源重试：", file=sys.stderr)
            print("     --source pubmed（生物医学）/ --source arxiv（预印本）/ --source crossref（按 DOI 或 ISSN）",
                  file=sys.stderr)
            print("   或稍后重试；OpenAlex 检索接口单点故障时，单条记录查询通常仍可用。", file=sys.stderr)
        sys.exit(1)
    if errors:
        sys.exit(3)  # 部分源失败：有结果但不完整，调用方可以据此降级而不是当成完整结果


if __name__ == "__main__":
    main()
