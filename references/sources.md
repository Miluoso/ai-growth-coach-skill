# 找论文

> 【当前有效】检索接口、查新、引文雪球与中文文献覆盖范围。

> 回答一个具体问题：**"让 AI 帮我查最新论文"落到哪几个接口上。**

## 结论

- **英文各学科**：能查，覆盖面广。主源 OpenAlex，医学加 PubMed，预印本用 arXiv / bioRxiv / medRxiv。
- **中文文献**：只能查到一部分，限有 DOI 的那部分。CNKI、万方、维普都没有公开 API。
- **新论文**：能追。arXiv、bioRxiv、medRxiv 按日期取最新，OpenAlex 按出版日期窗口取最新。

---

## 一、可用的接口

| 源 | 覆盖 | 查新 | 主要用途 |
|---|---|---|---|
| **OpenAlex** | 全学科，2.5 亿+ 作品 | ✅ 按出版日期窗口 | **主发现源** |
| **Crossref** | DOI 元数据 | — | DOI 核验、按 ISSN 列期刊目录 |
| **PubMed** | 生物医学 | ✅ 按发布日期 | 临床研究 |
| **Europe PMC** | 生物医学 + 部分预印本 | ✅ 默认时间倒序 | 只在补医学最新时用；短语约束弱，会拆词，不参与 `--source all` 的自动合并 |
| **arXiv** | 物理、CS、数学、统计 | ✅ 按提交日期 | 最新预印本 |
| **bioRxiv** | 生命科学预印本 | ✅ 按日期区间 | 生命科学最新 |
| **medRxiv** | 医学预印本 | ✅ 按日期区间 | 医学最新 |
| **Unpaywall** | 开放全文链接 | — | 拿到 DOI 后找免费全文 |

都是免费、无需 key 的正规学术基础设施（OpenAlex、Crossref、Europe PMC、arXiv 分别由 OurResearch、DOI 注册机构、欧洲生物信息研究所、康奈尔维护）。

**付费/受限的**：Google Scholar 无公开 API；Semantic Scholar 免费层限流严重；CNKI 类中文库需机构账号。

**联系邮箱（可选）**：请求头只带仓库地址，不含任何个人邮箱。要进 OpenAlex / Crossref 的 polite pool（限流更宽），设 `LIT_SEARCH_CONTACT=you@example.com` 或加 `--contact you@example.com`；此时 OpenAlex 请求会附带 `mailto=`。

---

## 二、命令

脚本在 `scripts/lit_search.py`，零依赖。

```bash
# 按话题检索（主用法）
python scripts/lit_search.py "spacing effect" --since 2000 --limit 10

# 只要开放获取的
python scripts/lit_search.py "desirable difficulties" --oa-only --limit 10

# 核验 DOI 是否真实存在（必做）
python scripts/lit_search.py --verify 10.1037/0003-066X.43.8.627

# 查新：全学科最近 7 天
python scripts/lit_search.py --recent 7 --limit 10

# 查新：某个主题最近 60 天
python scripts/lit_search.py "retrieval practice" --recent 60 --limit 10

# 查新：arXiv / bioRxiv / medRxiv
python scripts/lit_search.py --recent 7 --baseline arxiv --limit 10
python scripts/lit_search.py --recent 4 --baseline biorxiv --limit 10
python scripts/lit_search.py --recent 3 --baseline medrxiv --limit 10

# 中文期刊：按 ISSN 列目录
python scripts/lit_search.py --journal-issn 0439-755X --limit 20

# 引文雪球：从一篇种子往外滚（关键词检索覆盖不到的部分）
python scripts/lit_search.py --snowball 10.1017/s0140525x01003922 --limit 8
python scripts/lit_search.py --snowball "spacing effect" --direction back --limit 5
python scripts/lit_search.py --snowball 10.1037/0003-066x.43.8.627 --depth 2

# 医学
python scripts/lit_search.py "metacognition intervention" --source pubmed --since 2024
```

输出是表：标题 / 年 / 期刊 / DOI / 被引 / 来源 / 证据提示。表尾那句"下一步不许跳"是重点——被引高不代表结论对，新不代表可靠。

---

## 二·五、引文雪球

关键词检索的前提是"作者用的词和你搜的词一致"。跨学科、跨年代、术语变迁的情况下这个前提经常不成立，因此需要第二条路：沿引文网络走。

| 方向 | 含义 | 用来做什么 | 命令 |
|---|---|---|---|
| **后向** references | 种子引用了谁 | 找源头、找被后来研究当作基础的那篇 | `--direction back` |
| **前向** cited-by | 谁引用了种子 | 找后续验证、扩展、反驳；这是判断"结论是否还成立"的主要途径 | `--direction fwd` |
| 两跳 | 前向结果再展开一层 | 找综述的综述；也最容易跑偏，限 depth 2 | `--depth 2` |

种子可以是 DOI、OpenAlex ID（`W...`）或标题（取最匹配的一条，会打印出来让你确认）。

```
python scripts/lit_search.py --snowball 10.1111/j.1467-9280.2006.01693.x --limit 5
#  ℹ 种子：Test-Enhanced Learning: Taking Memory Tests Improves Long-Term Retention（2006，被引 4175）
#  前向第 1 条：Improving Students' Learning With Effective Learning Techniques（2013，被引 4989）
#  后向第 1 条：Implicit memory: Retention without remembering（1990，被引 1530）
```

**边界**：引文网络只能沿"引用关系"走。完全不引用种子的平行研究、以及尚未被引用的新论文，都拿不到——这两类仍必须靠关键词检索和 `--recent` 查新。三条路是互补的，不是替代关系。

**做法**：关键词检索定下 1 篇最对题的，用它做种子滚一轮，比继续换关键词搜十次更有效。


---

## 三、两条关键规则

### 规则 1：短语必须整体加引号

不加引号时，检索接口会把短语拆成词。搜 `spacing effect` 会命中任何同时含 "spacing" 和 "effect" 的文献，包括材料学里的"晶面间距"和石油测井论文。加引号后结果数大幅收敛，排序质量完全不同。

**脚本已默认加引号。手工拼 URL 时必须自己加。**

### 规则 2：Crossref 不是搜索引擎

Crossref 是 DOI 的登记机构，不是文献发现工具。它忽略引号、相关性排序基本等同于按被引排序——用 `query.title="spacing effect"` 请求，返回的会是高被引但完全无关的论文（石墨烯、临床试验之类）。

**规则：Crossref 只做两件事——核验 DOI、按 ISSN 列期刊目录。话题发现交给 OpenAlex。**

这条值得单独强调，因为"用 AI 查文献"最常见的失败不是查到假论文，而是**查到一批真实存在、但和问题毫无关系的论文**——它们能通过所有核验，比假论文更难识别。

---

## 四、中文文献

有 DOI 的中文期刊，按 ISSN 翻 Crossref 目录即可。《心理学报》（Acta Psychologica Sinica，ISSN 0439-755X）在库里 2404 条，可列目录、可核验 DOI。

```bash
python scripts/lit_search.py --journal-issn 0439-755X --limit 20
```

两点限制：**标题被英文化**，所以不能按中文关键词检索，只能按 ISSN 翻或用英文标题搜；收录范围只到有 DOI 的那部分期刊。

没有 DOI 的中文期刊不在覆盖范围内，跳过即可——需要时用 `site:cnki.net 关键词` 拿标题和摘要，够判断有没有人做过这个方向。

---

## 五、怎么追新论文

分两类：能接进脚本的，和只能人工看的。

### 能接进脚本（上面 `--recent` 已实现）

| 需求 | 用哪个 | 说明 |
|---|---|---|
| 全学科"最近有什么" | OpenAlex `--recent N` | 按出版日期窗口，覆盖最广 |
| CS / 物理 / 数学最新 | arXiv `--baseline arxiv` | 按提交日期，能拿到当天 |
| 生命科学最新 | bioRxiv `--baseline biorxiv` | 按日期区间，附带新论文总数 |
| 医学最新 | medRxiv `--baseline medrxiv` | 同上 |
| 临床研究最新 | PubMed `--source pubmed --since` | 按发布日期 |

### 只能人工看（有网页或邮件提醒，无免费 API）

这些是"别人已经做好的新论文聚合"，适合当信息源，不适合自动化：

| 服务 | 适合 | 形态 |
|---|---|---|
| **Hugging Face Daily Papers** | AI 领域每日精选，带讨论热度 | 网页 |
| **alphaXiv** | arXiv 论文的社区讨论层 | 网页 |
| **Papers with Code** | 论文 + 代码实现 | 网页 |
| **Connected Papers / Litmaps / ResearchRabbit / Inciteful** | 从一篇种子论文扩展出相关网络 | 网页，需注册 |
| **Semantic Scholar Alerts** | 按关键词/作者订阅新论文 | 邮件 |
| **Google Scholar Alerts** | 同上，覆盖最广 | 邮件 |
| **bioRxiv / medRxiv / arXiv 的 RSS** | 按分类订阅 | RSS |

**用法建议：** 自动化交给脚本（一次拿 10–20 条标题做初筛），精读和订阅交给这些服务。**不要试图把"每天跟踪所有新论文"做成自动化流程**——那个量级没人读得完，而订阅 3–5 个真正相关的源就够。

---

## 六、按领域选源

| 领域 | 首选 | 补充 |
|---|---|---|
| 认知科学 / 心理学 / 教育学 | OpenAlex | Crossref 核验 |
| 医学 / 临床 | PubMed | medRxiv（最新）、Europe PMC |
| 生命科学 | bioRxiv | Europe PMC、PubMed |
| 计算机 / AI | arXiv | OpenAlex（会议论文） |
| 物理 / 数学 / 统计 | arXiv | OpenAlex |
| 材料 / 化学 / 工程 | OpenAlex | Crossref（按 ISSN） |
| 经济 / 金融 | OpenAlex | Crossref（工作论文常不在期刊库） |
| 社会科学 / 人文 | OpenAlex | Crossref（书籍章节覆盖弱） |
| 法学 | Crossref | 中文法学基本查不到 |
| 中文任何领域 | ISSN 目录 + 人工 | `web_search site:` |

---

## 七、顺序（不许跳步）

0. **记下检索留痕**——没有这一条，你的结论无法被复核，也无法被自己推翻：

```
检索式："spacing effect" AND cepeda
数据源：openalex（--since 1990）
命中数：765　初筛后保留：3　纳入：1
日期：2026-12-10
纳排理由：排除 764 条（与记忆巩固无关的工程材料文献）；保留 Cepeda 2006 因其为元分析
```

这段跟着调研结论一起存。半年后你要么能复核它，要么能发现当时漏了什么——两种都是有价值的。

1. **先有可证伪的问题**——不是"我想了解 X"，是"X 在什么条件下成立"
2. **查 5–10 条**，看标题判断这个领域有没有对应研究
3. **挑 1–2 条 `--verify`**，确认 DOI 真实、作者年份对得上
4. **读摘要**
5. **判证据等级**（RCT / 元分析 / 综述 / 横断面 / 预印本）
6. **自己复述 3–5 句**，然后才存进记忆库

第 3 步不能省。这套方法最怕的不是"查不到"，是"查到一个假的"——因为假的会被你自己解释一遍，然后记牢。

---

## 八、做不到的事

| 做不到 | 替代 |
|---|---|
| 无 DOI 的中文期刊、国内非期刊文献 | 按 ISSN 翻 Crossref（有 DOI 的）；或 `site:cnki.net` 看标题摘要 |
| 一键拿到所有 PDF | Unpaywall 找开放版；图书馆 |
| 判断论文结论对不对 | 只能由人做，且要交叉验证 |
| 覆盖非英文非中文的小语种 | 基本放弃，或用该国国家库 |

---

## 九、年度复核

文献会腐化：撤稿、复制失败、结论被更大的样本推翻。静态文献表在三年内必然过时，因此每年做一次，只做三步。

**第一步：对有 DOI 的文件批量核验。**

```bash
python scripts/lit_search.py --verify-file references/evidence.md
```

抽出文件里所有 DOI 逐个查 Crossref，输出「存在 N / 共 M」与查不到的清单。

**第二步：撤稿比对。** Crossref 的 Retraction Watch 数据集每日更新，是全量撤稿记录：

```
http://api.labs.crossref.org/data/retractionwatch
```

下载 CSV 后用 DOI 列做一次 join。命中即在文献表里标注「已撤稿」，并从方法里移除对应机制。

**第三步：无 DOI 的条目按 作者 + 年份 + 期刊 人工核验。** `evidence.md` 的条目以这三项定位，不依赖 DOI——因为约六成条目所在期刊的 DOI 在 Crossref 里检索噪声大，自动匹配的误判率高于人工核对。每年抽查 10 条，优先查支撑核心机制的那几条（`[元分析]` 与 `[RCT]` 优先）。

**复核记录写在哪**：`evidence.md` 末尾的「待核实清单」下加一行日期与结论，不新建文件。这样下次打开就知道哪些数字是当年核过的。

**接口解决的是"找得到"，不是"看得懂"。** 后者只能自己做——所以第 6 步永远不能外包。
