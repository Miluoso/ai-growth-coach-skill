# 验证数据

> 【当前有效】自跑验证数据；触发率与遵从度为「未验证」，见文末客户端运行器一节。

> 两份可复核的运行数据：**测试套件在不同安装形态下的结果**，以及**命令行边界输入的退出码矩阵**。
>
> 复跑：`python tests/manual_checks.py runs` 与 `python tests/manual_checks.py robust`。

## 一、测试套件（86 条，离线，不需网络）

### 同目录重复 5 次

| 次 | 用例 | 跳过 | 结果 | 耗时 |
|---|---|---|---|---|
| 1 | 86 | 0 | OK | 3.19 s |
| 2 | 86 | 0 | OK | 2.94 s |
| 3 | 86 | 0 | OK | 2.94 s |
| 4 | 86 | 0 | OK | 3.10 s |
| 5 | 86 | 0 | OK | 2.84 s |

5/5 通过，无偶发失败；中位耗时 2.94 s，极差 0.35 s（2026-12-21 复测，Windows，Python 3.11.9）。同一天两次复测分别为 10.48 s 与 2.94 s，耗时随机器负载波动，判据只看通过率。

### 三种安装形态（关键：不依赖克隆目录名）

| 形态 | 目录名 | 用例 | 跳过 | 结果 |
|---|---|---|---|---|
| README 装法，无 `.git` | `ai-growth-coach` | 86 | 1 | OK |
| 任意目录名，带 `.git` | `random-name-xyz` | 86 | 0 | OK |
| 中文 + 空格目录名，无 `.git` | `我的技能 clone` | 86 | 1 | OK |

跳过的 1 条是 git 索引检查（`test_templates_are_tracked`），它只在 `.git` 存在时有意义；其余 85 条在任何目录名下都必须通过。

**这一栏是为了防住一个已经发生过的 bug**：早期测试里写着 `assertEqual(os.path.basename(ROOT), "ai-growth-coach-skill")`，与 README 的"仓库名可不同"直接冲突——把仓库 clone 成 `ai-growth-coach`（README 推荐做法）或 CI 检出到随机路径，整轮测试就会红。现在的断言只查 `SKILL.md` 的 `name` 与 `.claude-plugin/marketplace.json` 的 plugin name 是否一致，不碰文件系统目录名。

### Python 版本

| 版本 | 用例 | 结果 |
|---|---|---|
| 3.11.9 | 86 | OK |

（同机另一个解释器指向同一路径，因此只列一行；测试仅用标准库，无第三方依赖。）

## 二、命令行边界输入（退出码矩阵）

| 输入 | 退出码 | 提示 | 期望 |
|---|---|---|---|
| `lit_search.py ""` | 2 | 检索词为空 | 参数错 |
| `lit_search.py "   "` | 2 | 检索词为空 | 参数错 |
| `--since abc` | 2 | 要四位年份 | 参数错 |
| `--limit 0` | 2 | 必须是正整数 | 参数错 |
| `--limit -3` | 2 | 必须是正整数 | 参数错 |
| `--recent 0` | 2 | 至少 1 天 | 参数错 |
| `--verify ""` | 2 | — | 参数错 |
| `--verify not-a-doi` | 1 | Crossref 404，别引用 | 查不到 |
| `--verify-file 不存在的文件` | 2 | 读不到文件 | 参数错 |
| `--snowball 垃圾种子` | 1 | 种子没解析到：标题与输入不符 | 查不到 |
| `--journal-issn nope` | 1 | Crossref 500 | 查不到 |
| `--source nope` | 2 | argparse 拒绝 | 参数错 |
| `check_progress.py 不存在` | 2 | 读不到文件 | 参数错 |
| `check_progress.py 空文件` | 1 | 缺 schema | 不合规 |
| `check_progress.py 随机文本` | 1 | 缺 schema | 不合规 |
| `check_progress.py CRLF 示例` | 0 | 通过 | 通过 |
| `check_progress.py BOM 示例` | 0 | 通过 | 通过 |
| `check_progress.py 模板 --strict` | 0 | 通过 | 通过 |
| `check_progress.py 示例 --strict` | 0 | 通过 | 通过 |
| 从其他工作目录调用校验器 | 0 | 通过 | 不依赖 cwd |

结论：**没有崩溃，没有未定义的退出码**（只出现 0/1/2/3）。0=成功，1=查不到，2=参数错，3=部分数据源失败。

**依赖上游的 3 条**：`--verify not-a-doi`（Crossref 404）、`--journal-issn nope`（Crossref 500）、`--snowball 垃圾种子`（OpenAlex 标题检索）——它们要网络与上游响应，其余 17 条纯本地，可离线复现。

**2026-12-21 复核**：`manual_checks.py robust` 重跑发现 `--snowball "zzzz-not-exist-9999"` 返回 0 而不是 1——OpenAlex 对任意查询词都会返回一条「最像」的论文，代码直接取了第一条，于是垃圾种子静默解析成一篇纳米科学论文、输出 20 条无关记录。修复：`_resolve_seed` 的标题分支要求查询词（去停用词）至少 60% 出现在返回标题里，否则报「种子没解析到」并退出 1；补 3 条断言（`TestSeedResolution`）。

## 三、这轮扫查修掉的问题

| # | 问题 | 证据 | 修法 |
|---|---|---|---|
| 1 | 测试断言克隆目录名，违反"仓库名可不同" | 上述三形态 | 改为断言 `name` 与 marketplace plugin name 一致；目录名不作断言 |
| 2 | 无 `.git` 时 git 索引检查会红 | README 装法形态 | `skipUnless(.git 存在)` |
| 3 | `--limit -3` 直接发给 OpenAlex，返回 400 | 边界矩阵 | 参数校验，退出 2 |
| 4 | `--recent 0` 静默走成"打印帮助" | 边界矩阵 | 明确报错 |
| 5 | 空白检索词发给接口，被限流后报"数据源失败" | 边界矩阵 | 判定为空查询，退出 2 |
| 6 | 429 被当成普通失败，读起来像"没有相关研究" | `_try` 返回文案 | 单独提示限流 + `Retry-After` |
| 7 | 雪球种子解析失败仍退出 0 | 边界矩阵 | 无结果时退出 1 |
| 8 | ISSN 目录查不到仍退出 0 | 边界矩阵 | 无结果时退出 1 |
| 9 | `--verify-file` 读不到文件时报"文件里没有 DOI" | 边界矩阵 | 区分"读不到"（退出 2）与"没 DOI"（退出 1） |
| 10 | 批量核验测试依赖 Crossref 在线 | 断网即红 | 打桩 `verify_doi`，测试离线 |
| 11 | 卫生检查会命中自己的字面量（初版写成子串匹配） | 当时 56 条，一跑就红 | 改为正则匹配真实调用 `assert...basename(ROOT)` |


## 四、上游故障时的行为（实测）

抓这组数据时 OpenAlex 检索接口正在返回 503（`/works?search=` 与 `filter=title_and_abstract.search:` 全部 503，而单条记录 `/works/W...` 仍 200，Crossref 200）。

| 检查 | 结果 |
|---|---|
| 脚本行为 | 打印"所有数据源都失败了…别把它当成'没有相关研究'" + 换源建议，**退出码 1** |
| 换源可用性 | `--source arxiv` 同一查询仍返回 2 条 |
| 单条 DOI 核验 | 正常（Crossref 200） |

结论：上游 5xx 时脚本不会静默成功，也不会把"查不成"说成"没结果"；已在 `_try` 里对 5xx 重试一次，并在全失败分支给出替代源。


## 五、CI（自动执行的同一套检查）

`.github/workflows/tests.yml` 在每次 push 与 PR 上跑：

| 作业 | 矩阵 | 检查 |
|---|---|---|
| `unittest` | Python 3.11 / 3.12 × Ubuntu / Windows | 86 条测试、账本校验器（模板 + 示例，`--strict`）、CLI 帮助可用 |
| `packaging` | Ubuntu | 复制成别的目录名后测试仍通过；ZIP 根目录为 `ai-growth-coach/` 且条目不含反斜杠；`description` ≤ 200 字符且含 5 个必含触发词 |

徽章：README 顶部。CI 只跑离线检查，不访问任何学术接口——上游故障不会让构建变红。

首次接入记录：`f2e6601` 的运行为 3 失败 2 通过（两个 Windows 作业在测试步骤失败），根因见第六节；修完编码后 `2279c4a` 的运行为 **5/5 全部成功**（py3.11/3.12 × ubuntu/windows + 打包作业）。

另有一个与本仓库无关但影响本地复跑的细节：本机 Python 是嵌入式发行版，`sys.path` 不含当前目录，`python -m unittest tests.xxx` 无法导入；统一用 `python -m unittest discover -s tests -t .`，标准发行版与嵌入式发行版都可用。


## 六、跨平台编码（CI 抓出来的）

首次接入 GitHub Actions 时，两个 Windows 作业在测试步骤失败，两个 Ubuntu 作业通过。

| 排查 | 结果 |
|---|---|
| 排除换行符 | 全仓已是 LF（`.gitattributes` 统一），本地用全 LF 副本复跑仍通过 |
| 定位 | `PYTHONIOENCODING=cp1252` 下打印中文 → `UnicodeEncodeError: 'charmap' codec can't encode characters` |
| 原因 | Windows runner 的管道输出默认不是 UTF-8；脚本与测试都会打印中文与 `❌`/`⚠` |

修法两层：

1. 脚本自身修正——`scripts/lit_search.py` 与 `scripts/check_progress.py` 启动时把 stdout/stderr 重设为 UTF-8（`errors="replace"` 兜底），Windows 用户本地运行也不会崩。
2. 工作流与测试——workflow 顶层设 `PYTHONUTF8=1` / `PYTHONIOENCODING=utf-8`，并在环境步骤里打印一次中文自检；测试调用 `main()` 时用 `quiet()` 吞掉输出，测试只关心退出码与行为。
3. 回归锁定——新增 3 条测试，在 `PYTHONIOENCODING=cp1252` 下用子进程跑 `lit_search.py --help`、`check_progress.py`、空查询报错，断言无 `UnicodeEncodeError`。


## 七、2026-12-13 复审后的改动与实测

外部审查列出 6 项问题，逐项核对后的处理与证据：

| 项 | 核对结果 | 处理 | 可核对的证据 |
|---|---|---|---|
| 文档里的测试条数三处矛盾（39 / 56） | 该快照已过时；现为 86 | 三处统一，并加 3 条断言：README 与 SKILL.md 里的条数必须等于 `def test_` 实际数量 | `TestCountedNumbers` 3 条通过；实测 70 |
| `description` 379 字符被 claude.ai 截断到 200 | 属实 | 重写为 194 字符，同时低于规范 1024 与 claude.ai 200，任何客户端都不截断；含 14 个中文触发词、5 个英文触发词、3 个典型问法 | `TestDescriptionLengthConsistency` + CI 的 `description` 步骤；实测 194 |
| `STRICT_TLS = False` 默认关闭证书校验 | 属实 | 默认严格校验；只有 `--insecure` 或 `LIT_SEARCH_INSECURE=1` 才降级，降级警告写明结果可能被篡改 | `TestTLSDefaults` 4 条：默认不降级、显式降级只重试一次、其它网络错误不降级、`--insecure` 出现在帮助里 |
| `method.md` 49,811 字符单文件 | 属实（123 KB / 28,400 token） | 拆成 `references/method/` 十二节 + 索引；`research` 只读 04（9,743 字符 / 约 5,770 token），`decide` 读 05（10,815 / 6,424），`express` 读 06（8,247 / 4,904） | 拆分前后字符总数 49,811 完全一致；12 节正文逐行比对一致；`TestContextCostTable` 4 条锁定 README 成本表与实测 |
| `check_progress.py` 是可选项 | 属实 | 改为 `weekly` 第 ⑦ 步与 `review` 收尾的必做步骤，非 0 退出先修账本再给下周作业 | SKILL.md 与 `references/modes.md` 对应段落 |
| 触发与遵从未验证 | 属实，本地无法验证 | README §2 的未验证行与 §4「未验证」明示；不写"已验证" | README §2 / §4 |

测试规模从 59 增至 78（2026-12-21 加入 5 条文档状态断言与 3 条雪球种子断言后为 86）；五次重复运行与三种目录形态全部通过。


## 八、全仓口径核对（2026-12-20）

用脚本把"由文件派生的数字"全部重算并与文档对照，改了 14 处：

| 处 | 原值 | 实测 |
|---|---|---|
| `references/method.md` 索引表的 12 行字符数 | 拆节前的 615–10,748 | 682–10,815（加导航行后的实际值） |
| 索引正文「research 只读 04」 | 9,676 字符 | 9,743 字符 |
| README 触发评测条数（正文 + 目录树） | 20 条 | 27 条（12 正例 + 10 负例 + 5 边界） |
| README 单次成本 | research 约 11k、decide 约 12k，未列 express，未说明是否含常驻 SKILL.md | 统一按"常驻 SKILL.md + 本次读入"计：weekly 5.7k / research 13k / decide 12k / express 10k |
| README 状态文件项数 | 十项 | 十一项（漏了迁移记录，校验器 R2 要求 11 个章节） |
| README 目录树 SKILL.md 行数 | 254 行 | 已删除行数标注（实际 259 行，行数随编辑漂移） |
| README 目录树 change-log 计数 | 31 | 41（第一节 13 行相加即 41） |
| README 客户端/CI 检查数 | 另加两个 | 三个（补上 description ≤ 200 与触发词检查） |
| `references/method.md` 目录术语 | 引擎子节被称作「维度」 | 统一为「十二层」（维度只留给 5 维与 3 个横切维度） |
| `references/evidence.md` 层级指称 | 误区维度 / 检验与校准维度 / 动作维度 等 9 处 | 对应改为「层」；节奏、自主性支持改为「视角」 |
| change-log 第一节标题 | 31 处 | 41 处（与行合计、累计表一致） |
| change-log 结构级修正 | 累计 22 / 标题 12 | 统一为 12（第三节逐条列出即 12 条） |
| change-log 尾注 | 让「31」这个数字失去出处 | 「41」 |
| 版本号格式 | SKILL.md `1.0` / marketplace `1.0.0` | 统一为 `1.0.0` |

新增 4 条跨文件一致性断言（当时 74 条，现 86 条）：账本模板章节数 = README「十一项」= 校验器必备清单、触发评测条数 = README 声明、
change-log 第一节各行之和 = 标题数、引擎子节不叫「维度」。

脚本核对结果：数字、章节引用、路径引用、术语、14 项结构性条目、版本号全部一致。

## 九、真实客户端评测（运行器就绪，尚未跑出数据）

此前所有数据验的是"规格写对没有"，不是"模型照不照做"。这里记录把这两件事变成可跑数据的机制与当前状态。

| 项 | 内容 |
|---|---|
| 运行器 | `tests/client_eval.py`（零依赖；`selftest` 用假客户端离线自检，CI 每次跑） |
| 触发评测 | 27 条 × 3 次，每条一个全新会话（`--session-id` 随机 UUID + `--no-session-persistence`） |
| 触发判定 | `stream-json` 里的 `tool_use`：`Skill` 工具或 `Read`/`Bash` 命中 `SKILL.md`，不靠猜文本 |
| 遵从度 | 60 条行为断言，每条判"路由 / 必须做到 / 必须不做"三条，全过才记 P，由第二次模型调用（裁判）判 |
| 技能装载 | 复制进临时工程的 `.claude/skills/ai-growth-coach/`，不动用户目录 |
| 报告 | 自动写 `evals/client-run-<子命令>.md`（触发率表 + 60 条明细 + 失败原因） |

**2026-12-21 状态**：本机装了 Claude Code CLI 2.1.353 并跑通到鉴权一步——`claude -p` 返回 `api_error: no_credential`；
`claude setup-token` 需要 Claude 订阅（Pro/Max），当前 claude.ai 账号为 Free 套餐，授权未完成。
**因此尚无真实客户端数据，README 与 `evals/trigger-evals.md` 仍标「未验证」，不写任何通过率。**

解锁方式二选一：

```bash
# 1) 订阅账号：跑一次交互式授权（长驻 1 年 token）
claude setup-token
# 2) 或用 API key
export ANTHROPIC_API_KEY=...
# 然后跑全量（约 200 次调用：27×3 触发 + 60 遵从 + 60 裁判）
python tests/client_eval.py all --claude "<claude.exe 路径>" --model sonnet
```

## 十、引用逐条核对（2026-12-21）

方法：`scripts/lit_search.py --verify` 核 DOI；Europe PMC / OpenAlex / Semantic Scholar 取一手摘要；开放全文在 PMC 页面检索关键词；Crossref 核 ISSN 条目数与卷期页码。

| 引用 | 核到的数字 | 与正文关系 | 依据 |
|---|---|---|---|
| Bastani et al. 2025, *PNAS* 122(26):e2422633122 | 练习阶段 GPT Base +48%、GPT Tutor +127%；撤掉 AI 闭卷：Base −17%，Tutor 与对照统计上无差异（点估计 −0.004） | 一致 | PMC 全文 |
| Kestin et al. 2025, *Sci Rep* 15:17458 | n=194（233 人报名，194 人纳入）；线性回归 0.63（作者注明受天花板效应低估），分位数回归 0.73–1.3 | 修正表述 | PMC 全文 |
| Kosmyna et al. 2025, arXiv:2506.08872 | n=54（Session 4 仅 18 人）；摘要写 "LLM users also struggled to accurately quote their own work"、所有权感最低 | 一致；83% 未在摘要出现，见下 | arXiv 摘要 |
| Bisra et al. 2018 | 69 个效应量、64 篇报告，g=0.55 | 补入效应量数与报告数 | Springer 摘要 |
| Abrami et al. 2015 | 341 个效应量，g+=0.30 | 补入数值 | 摘要 |
| Deci et al. 1999 | 128 项实验；d=−0.40 / −0.36 / −0.28；正反馈 +0.33、自评兴趣 +0.31 | 补入数值，移出待核实 | 摘要 |
| Gollwitzer & Sheeran 2006 | 94 项检验，d=0.65 | 一致 | 摘要 |
| Kluger & DeNisi 1996 | 607 个效应量、23,663 个观测，d=0.41，摘要写 "over 1/3" 降低表现 | 修正（原写 38%、23,663 人） | 摘要 |
| Macnamara et al. 2014 | 游戏 26% / 音乐 21% / 体育 18% / 教育 4% / 职业 <1% | 一致；"88 项研究"移入待核实 | 摘要 |
| Lally et al. 2010 | 96 人 84 天；达 95% 自动化 18–254 天；漏一天不显著 | 一致；"中位 66 天"移入待核实 | 摘要 |
| Sala et al. 2019 | k=99/119/233；远迁移 small or null；控制安慰剂与发表偏倚后为 0 | 一致 | 摘要 |
| Budzyń et al. 2025, *Lancet Gastroenterol Hepatol* 10(10):896–903 | 波兰 4 中心、1,443 例；ADR 28.4%（226/795）→22.4%（145/648），差 −6.0%（95% CI −10.5 至 −1.6，p=0.0089），OR 0.69（0.53–0.89） | 补入 CI 与样本，撤销「待核实」 | 摘要 |
| Ludyga et al. 2020, DOI 10.1038/s41562-020-0851-8 | 80 项 RCT，摘要只写 summary effect "small"，数值在正文 | 仍待核实 | 摘要 |
| 《心理学报》ISSN 0439-755X | Crossref 条目 2404 条 | 一致 | Crossref |
| 竞品星标 | wp-a/nature-academic-search 449★；O0000-code/paper-search-pro 304★ | 更新（原 433★ / 287★） | GitHub API |

**仍未核到**（保留在 `references/evidence.md` 待核实清单）：Hattie「表扬 d≈0.14」、Roediger & Karpicke 的 81/75 与 56/42（付费墙）、Lally 的「中位 66 天」、Macnamara 的「88 项研究」、Dell'Acqua 2022「Falling Asleep at the Wheel」（OpenAlex 与 Crossref 均无记录）、Kosmyna 的「83%」（摘要未列）。
