# 同类项目扫描（可复核记录）

> 【当前有效】抽查记录：8 组查询、每页 15 条，非全站统计。

> 目的：给 README §4「证伪的假设」提供可核对的依据，而不是一个没有出处的数字。
>
> 复查方式：下面每条查询都可以原样重跑（GitHub Search API，无鉴权，每页 15 条，按 star 排序）。

## 一、查询与命中（2026-12-13 重跑）

| 查询 | total_count | 本页取回 |
|---|---|---|
| `agent skill literature search` | 67 | 15 |
| `claude skill arxiv` | 199 | 15 |
| `agent skills pubmed` | 56 | 15 |
| `skills semantic scholar` | 64 | 15 |
| `claude-skills literature review` | 43 | 15 |
| `agent skill scientific papers` | 33 | 15 |
| `topic:agent-skills papers` | 查询失败（API 报错） | 0 |
| `topic:claude-skills research` | 查询失败（API 报错） | 0 |

去重后 **83 个仓库**。前两次运行（含 topic 查询成功时）为 111 个——**数字随查询集变化，因此正文只用"抽查"而非"全站统计"**。

## 二、按 star 排序的前 25 个

| ★ | 仓库 | 一句话 |
|---|---|---|
| 6,571 | WUBING2023/PaperSpine | AI for Science skill：综述、分析、作图 |
| 4,088 | Nanako0129/sepia | 去 AI 味写作 |
| 1,625 | zsyggg/paper-craft-skills | 论文深读、漫画、摘要 |
| 1,562 | 917Dhj/DeepPaperNote | 单篇论文 → Obsidian 笔记 |
| 1,101 | LeonChaoX/qinyan-academic-skills | 182 个学术 skill 合集 |
| 1,040 | beita6969/ScienceClaw | 可验证的自我进化 |
| 836 | Ar9av/PaperOrchestra | 自动写论文 |
| 738 | WenyuChiou/ai-research-skills | 研究工作流 SKILL.md 目录 |
| 671 | harshaneel/humanize | 去 AI 味 |
| 511 | duyunzhoudyz/dyz-med-paper-skills | 面向中国医生的 32 个技能（含 PubMed 检索） |
| 507 | appautomaton/latex-arxiv-SKILL | arXiv 综述论文的 agentic harness |
| 441 | UditAkhourii/neuroarxiv | 设计前先查 arXiv 先例 |
| **449** | **wp-a/nature-academic-search** | **多源文献检索 + 字段级引用核验 + Zotero** |
| 425 | Aperivue/medsci-skills | 医学：PubMed / CrossRef / OpenAlex 查参考 |
| 301 | ShZhao27208/Aut_Sci_Write | 检索下载（WoS/Elsevier/Springer）+ 写作 |
| **304** | **O0000-code/paper-search-pro** | **文献发现 skill，含 citation chasing** |
| 237 | ZhangNy301/citation-assistant | Semantic Scholar 引文工作流 |
| 167 | 20235106-huynk/rosettex | 论文翻译 |
| 130 | keemanxp/slr-prisma | PRISMA 2020 系统综述 |
| 126 | O0000-code/awesome-academic-skills | 学术 skill 索引 |
| 71 | sunnnybala/Rstack | 研究自动化 |
| 67 | brycewang-stanford/lit-review-agent-tools | 70+ 综述工具的清单 |
| 65 | SunandBean/paper2video | 论文 → 视频 |
| 56 | yhbcode000/paper-share-skills | 论文 → 幻灯片 |
| 53 | xf686/Meet-Reviewer-2 | 投稿前红队审稿 |

## 三、能力核对（对 8 个仓库读 README 全文做关键词扫描）

方法：取 GitHub `/repos/{owner}/{repo}/readme` 的正文，小写后统计关键词。**只读 README，不读源码**——这是本记录最大的局限。

| 仓库 | 雪球相关关键词 | 检索接口 |
|---|---|---|
| wp-a/nature-academic-search | `cited_by` | openalex, pubmed, crossref, arxiv, semantic scholar, doi |
| O0000-code/paper-search-pro | `citation chas(ing)` | openalex, pubmed, crossref, arxiv, semantic scholar |
| Aperivue/medsci-skills | 无 | openalex, pubmed, crossref, arxiv, doi |
| ZhangNy301/citation-assistant | 无 | crossref, arxiv, semantic scholar, doi |
| keemanxp/slr-prisma | 无 | doi |
| WenyuChiou/ai-research-skills | 无 | 未提具体接口（MCP） |
| LeonChaoX/qinyan-academic-skills | 无 | openalex, pubmed, arxiv |
| duyunzhoudyz/dyz-med-paper-skills | 无 | pubmed |

## 四、结论（修正此前一个错误判断）

**此前 README 写过"引文雪球在开源生态里零命中、检索与核验这几块是空的"。这句话是错的。**

- 引文扩展：`paper-search-pro` 明确提供 citation chasing，`nature-academic-search` 用 `cited_by` 做前向扩展。
- 多源检索 + DOI/引用核验：至少 4 个仓库在做，其中 `nature-academic-search` 做到字段级核验、并接 Zotero。

因此**文献检索这一层不构成本项目的差异**，它只是必要配置。

仍然成立的差异只有一条，且它不在检索层：

| 能力 | 本项目 | 抽查的 8 个同类仓库 |
|---|---|---|
| 个人校准（预测—实测卡、Brier、ABAB 撤除设计） | 有 | 未见 |
| 跨月状态账本（周次连续、DoD 四档、断更阶梯） | 有 | 未见 |
| 三引擎闭环（调研→决策→表达，按失衡排任务） | 有 | 未见 |
| 论文写作 / 文献综述流水线 | 无 | 有，且更细 |

## 五、这份记录的局限（写进结论前必须承认）

1. **只读 README**：功能可能在代码里，也可能在 README 里被夸大。
2. **关键词不等于能力**：没写 `snowball` 不代表没有，写了也不代表能用。
3. **查询覆盖有限**：8 组查询、每页 15 条、API 对 topic 表达式报错；同类仓库存在但没被这 8 组词命中。
4. **star 不是质量**：高 star 仓库可能与需求无关（如去 AI 味工具）。

因此正文只能写"抽查到 X，未见 Y"，不能写"生态里没有 Y"。
