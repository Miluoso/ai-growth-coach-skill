# AI Growth Coach · AI 成长教练

![tests](https://github.com/Miluoso/ai-growth-coach-skill/actions/workflows/tests.yml/badge.svg)

## 1. 定位

把「用 AI 在一年内长出一项可验证的能力」做成一份可执行的 Agent Skill：三个引擎（调研记忆、决策训练、表达专修）由一个每周闭环驱动，只交付一周作业，强制闭卷自测、本人重写与来源核验。
产物是可机械校验的行为规格——`SKILL.md` 路由、`references/` 十二层方法与文献证据、两个零依赖脚本、86 条离线断言，中文，MIT，适用于 Claude Code、claude.ai 及兼容 Agent Skills 的客户端。
最强结果：86 条断言 5 次重复全过、CI 5/5 通过；**触发率与模型遵从度未在真实客户端实测**——运行器与评测集已就绪，缺登录凭据。

**AI 可以替你跑，不能替你长。**

## 2. 当前有效结果

只列现在仍成立、可复现的数字。`自跑` = 本仓库命令产出；`引用` = 一手文献，非本仓库产出；`未验证` = 无数据，不作承诺。

| 结果 | 数值 | 条件 / 数据 | 95% CI | 来源 |
|---|---|---|---|---|
| 离线断言 | 86/86 通过；重复 5 次 5/5 | Python 3.11.9，Windows，无网络 | 确定性断言，不适用 | 自跑 · [`evals/verification.md`](evals/verification.md) |
| CI | 5 个作业全绿 | GitHub Actions：3.11/3.12 × Ubuntu/Windows + 打包校验 | — | 自跑 · Actions 运行记录 |
| 边界退出码 | 20 条边界输入只出现 0 / 1 / 2 / 3（其中 3 条依赖上游响应，17 条可离线复现） | `lit_search.py` 参数校验与网络失败分支 | — | 自跑 · `evals/verification.md` §二 |
| 安装形态 | 3 种目录名（`ai-growth-coach`、随机英文名、中文带空格名）全过 | 有 `.git` 与无 `.git` 两种克隆 | — | 自跑 |
| `description` | 194 字符 | YAML 解析值 | 上限 1,024（旧帮助页写 200，按更严的 200 卡）| — | 自跑 |
| 上下文成本 | research ≈13k / decide ≈12k / express ≈10k / weekly ≈5.7k token | 常驻 `SKILL.md` + 单次读入文件 | 估算 ±15% | 估算 · §5 |
| 触发率 | 无数据 | 27 条触发评测（12 正例 / 10 负例 / 5 边界）已备好 | — | 未验证 |
| 遵从度 | 无数据 | 60 条行为断言已备好，`tests/client_eval.py` 可驱动 | — | 未验证 |

证据基础（全部为引用，非本仓库产出）：

| 结果 | 数值 | 条件 / 数据 | 95% CI | 来源 |
|---|---|---|---|---|
| 练习阶段成绩 | 直接给答案 +48%、只给提示 +127%；撤掉 AI 后闭卷 **−17% / ≈0** | Bastani et al. 2025, *PNAS* 122(26)，n≈1000，三臂 RCT | 原论文报告 | 引用 |
| 主观感受与实测成绩 | 符号相反 | 同上 | — | 引用 |
| 专用 AI tutor 学习增益 | 线性回归 0.63σ（受天花板效应低估）；分位数回归 0.73–1.3σ；用时更短 | Kestin et al. 2025, *Scientific Reports* 15:17458，n=194（233 人报名） | 原论文报告 | 引用 |
| 难以引用刚写的内容 | 摘要原话：LLM 组 struggled to accurately quote their own work；所有权感最低（具体比例待核实） | Kosmyna et al. 2025, arXiv:2506.08872，n=54，**预印本** | — | 引用 |
| 反馈干预 | 平均 d=0.41，但超过 1/3 的干预降低表现 | Kluger & DeNisi 1996, *Psychological Bulletin*，607 个效应量、23,663 个观测 | — | 引用 |
| 自我解释诱导 | g=0.55，跨年龄学科稳健 | Bisra et al. 2018, *Educational Psychology Review* | — | 引用 |
| 实施意图（if-then） | d=0.65 | Gollwitzer & Sheeran 2006，94 项检验 | — | 引用 |
| 刻意练习解释方差 | 游戏 26%、音乐 21%、体育 18%、教育 4%、职业 <1% | Macnamara et al. 2014, *Psychological Science* | — | 引用 |
| 远迁移 | small or null | Sala et al. 2019 二阶元分析 | — | 引用 |
| MOOC 完课率 | 长期 <10%，第一周为流失高峰 | 多来源，二级证据 | — | 引用 |

每条引用的出处、证据等级与适用边界见 [`references/evidence.md`](references/evidence.md)；未能核到一级来源的数字单列在「待核实清单」，不进入结论。

## 3. 方法与数据

### 三个引擎

| 引擎 | 输入 | 动作 | 验收 |
|---|---|---|---|
| 调研记忆 | 任一观点、现象、争论 | 检索综述与原始论文 → 核验 DOI → 本人复述 → 存为「理解 + 出处 + 证据等级 + 一个问题」 | 能说清学界共识、争议位置与不成立的条件 |
| 决策训练 | 一个待决事项 | 5 维 × 5 难 × 当前档位 → 先押注并记录把握度 → 执行 → 结果回灌结算 | 事后能定位错在哪一维，偏差可计算 |
| 表达专修 | 逻辑 + 真实结果 | 论文式骨架 → 本人逐段重写 → 外行追问 | 外行能复述，且用词是本人的 |

```
init：定领域 + 定 DoD + 测档位（A/B/C）
        ↓
weekly（每周）  AI 布置 → 执行 → 回传卡点 → 生成下周
        ↓
review（每月）  校准对账 + 找失衡 + 撤脚手架
```

三引擎构成回路，缺任一环即变形：只有调研成为收藏癖，只有决策成为经验主义，只有表达成为空话。月度复盘的首要任务是找失衡，不是总结进步。

### 六个模式

| 触发语 | 模式 | 产出 |
|---|---|---|
| 想用一年改变 / 总是坚持不下来 | `init` | 领域、DoD、档位、第一周作业 |
| 看到有人说… / 这个说法对不对 / 有没有研究支持 | `research` | 综述与原始论文、DOI 核验、证据等级、争议与边界 |
| 要不要换工作 / 该选 A 还是 B | `decide` | 5×5 分析、押注记录、最坏情况与退出条件 |
| 这篇怎么写 / 我说不明白 | `express` | 骨架、本人重写、外行追问 |
| 这周做什么 / 我做完了 / 我没做完 | `weekly` | 四层反馈、按失衡排下一周 |
| 这个月怎么样 / 好像没进步 | `review` | DoD 对账、校准偏差、撤脚手架 |

### 数据与来源

- 证据：10 条一手文献，每条含出处、证据等级（RCT / 元分析 / 综述 / 横断面 / 预印本 / 观点）与适用边界；`references/evidence.md` 设专节记录争议与复制失败。
- 检索：`scripts/lit_search.py` 零依赖，7 个免费接口——OpenAlex（跨学科发现）、Crossref（DOI 核验、ISSN 目录）、PubMed、Europe PMC（医学）、arXiv、bioRxiv、medRxiv（预印本）；开放版全文另走 Unpaywall。
- 两条硬规则：短语必须整体加引号（否则被拆词，命中无关领域）；Crossref 不能当搜索引擎（忽略引号、按被引排序）→ 找到 DOI 必须 `--verify`。
- 引文雪球（`--snowball` 前向/后向/两跳）补的是关键词检索的结构性缺口（跨学科、跨年代、术语变迁）；它取不到不引用它的平行研究与尚未被引的新论文，那两类仍靠关键词检索与 `--recent`。
- 中文文献：有 DOI 的中文期刊可按 ISSN 翻 Crossref 目录（《心理学报》ISSN 0439-755X，库内 2404 条），标题被英文化；无 DOI 期刊不在覆盖范围。详见 [`references/sources.md`](references/sources.md)。

### 状态文件与合规

在工作目录读写 `growth-progress.md`（不在 skill 目录内，避免更新覆盖）。记录十一项：基本信息与档位 · DoD 清单 · 当前进度 · 每周历史 · 待解决卡点 · 校准记录（预测 vs 实际）· 无 AI 基线 · 迁移矩阵 · 月度复盘 · 断更记录 · 迁移记录。两条硬规则：**追加不覆盖**、**周次连续**（断更也记）。模板 [`templates/progress.md`](templates/progress.md)，填好的实例 [`examples/growth-progress.example.md`](examples/growth-progress.example.md)——实例含中断与未完成记录，状态文件是证据，不是作品集。

- 用户数据只留在用户自己的工作目录；`.gitignore` 以 `/` 锚定忽略 `/growth-progress.md`、`/memory/`、`/decisions/`、`/writing/`、`/weekly/`、`/notes/`。
- 仓库不含任何真实用户数据；`examples/` 为合成示例。
- 文献层只存 DOI 与公开元数据，不下载或再分发全文；代码 MIT。
- 不代写（不生成任何提交物）；不承诺跨领域自动生效；不承诺学完即变强；不承诺零投入有结果。

### 设计取舍

- 不给年度计划：年度计划依赖未知信息（可投入时长、卡点位置、兴趣稳定性），且一次性拉满负荷第一周即超载；定「这一年要长出的三样东西」，只交付第一周。一年 = 52 次可交付循环。
- 必须本人重写：只有主动生成的内容可提取；LLM 组难以准确引用自己刚写的内容、所有权感最低（引用，预印本 n=54；具体比例待核实）。
- 断更：漏一天不算（Lally et al. 2010：96 人 84 天，达 95% 自动化需 18–254 天；偶尔漏一天不显著损害）；连续漏两次降到最小动作，永不补作业。
- 学会的判据：闭卷自测（每月抽 5 条）、无 AI 基线（每月一次全程不用 AI 完成同类任务）、校准记录（判断前写把握度，事后算带符号偏差）。

## 4. 评估与证伪

**指标**：单次运行通过率（重复 5 次）、边界输入退出码分布、账本规则逐条断言、文档数字与实测的一致性断言。选它们是因为可被机器证伪——规则进了代码，就不需要「相信作者」。

**失败与修正**

- 首次接入 CI：Windows 作业因控制台编码（cp1252）抛 `UnicodeEncodeError`，两个 Python 版本皆红 → 脚本 stdout 改 UTF-8，工作流设 `PYTHONUTF8=1`；复跑 5/5 绿。
- 断言克隆目录名：用户装到任意名字即误报，也与 Agent Skills 规范冲突 → 改断言 `name` 与 marketplace plugin 一致，三种目录名复测全过。
- `method.md` 拆成 12 节后，索引里的字符数仍是拆前值 → 索引改为由实测重算，并加断言锁死。
- `description` 379 字符被 claude.ai 截断到 200，英文触发词丢失 → 压到 194，按更严的 200 卡。
- OpenAlex 短语被二次编码成 `%2522`，短语检索退化为分词 → 单次编码，并断言 `%2522` 不出现。
- 检索 UA 用 `contact: user` 占位符 → 改 `lit-search/1.0 (+仓库 URL)`，仅 `--contact` 时带 `mailto:` 进 polite pool。

**证伪的假设**

- 「多源检索与引文雪球是差异」不成立：抽查 8 组查询、83 个仓库，`cited_by` 与 citation chasing 已有 449★ / 304★ 的实现（2026-12-21 复核） → 检索层不构成差异，差异只在检索之后（可结算的预测、可校验的账本、按失衡排的每周作业）。记录见 [`evals/competitor-scan.md`](evals/competitor-scan.md)。
- 「AI 让学习更快」在直接给答案的用法上不成立：撤掉 AI 后闭卷 −17%（引用，Bastani et al. 2025）。

**未验证**

- 触发率与遵从度：账号为 Free 套餐，`claude setup-token` 授权无法完成，也无 `ANTHROPIC_API_KEY`；27 条触发评测与 60 条行为断言均为规格级检查，不代表模型会照做。实测数据补上前不宣称已验证。
- 中文文献只覆盖有 DOI 的期刊；竞品扫描是抽查（8 组查询、每页 15 条），不是全站统计。

## 5. 复现与 Demo

### 安装

| 方式 | 命令 |
|---|---|
| Claude Code 个人级 | `git clone https://github.com/Miluoso/ai-growth-coach-skill.git ~/.claude/skills/ai-growth-coach` |
| Claude Code 项目级 | `git clone https://github.com/Miluoso/ai-growth-coach-skill.git .claude/skills/ai-growth-coach` |
| 插件市场 | `/plugin marketplace add Miluoso/ai-growth-coach-skill` |
| claude.ai | 将文件夹重命名为 `ai-growth-coach` 后打 ZIP（根目录必须是该文件夹），在 Customize → Skills 上传 |

`SKILL.md` 的 `name` 为 `ai-growth-coach`，目标目录名必须与之一致，仓库名可不同。claude.ai 的 ZIP 需根目录为 `ai-growth-coach/` 且条目不用反斜杠（Windows 的「发送到 → 压缩文件夹」会写反斜杠）：

```bash
python -c "import shutil; shutil.make_archive('ai-growth-coach','zip','.','ai-growth-coach')"
```

`description` 长 194 字符（按 YAML 解析后的值计），低于规范与 [claude.ai 帮助中心](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) 现行的 1,024 上限（该页 2026-12 前写 200，按旧口径同样不截断），**任何客户端都不会截断**；内容依次是 14 个中文触发词、排除条件、5 个英文触发词、3 个典型问法。

### 校验

```bash
python -m unittest discover -s tests -t . -v                          # 86 条
python scripts/check_progress.py examples/growth-progress.example.md    # 账本规则
python scripts/lit_search.py "retrieval practice" --limit 3             # 检索可用性
```

| 命令 | 覆盖什么 | 失败时 |
|---|---|---|
| `unittest` | URL 单次编码（`%22` 不出现 `%2522`）、检索全失败退出码 1 / 部分失败 3、账本周次连续、偏差符号、断更天数、文档字符数与链接一致性 | 非 0 退出 |
| `check_progress.py` | schema 版本、11 个必备章节、两梯子取值域、周次连续、DoD 四档符号、偏差带符号、断更天数与起止一致、迁移记录 | 非 0 退出 |
| `lit_search.py` | 数据源连通 | 全失败 1，部分失败 3 |

CI（`.github/workflows/tests.yml`）在每次 push 与 PR 上跑：Python 3.11/3.12 × Ubuntu/Windows 各一轮断言与账本校验，另加三项只在 CI 做的检查——复制成别的目录名后测试仍须通过、claude.ai 的 ZIP 根目录与条目分隔符合规、`description` ≤ 200 字符且含必含触发词。

`evals/regression.md` 的 60 条断言与 `evals/trigger-evals.md` 的 27 条触发用例由 `tests/client_eval.py` 驱动真实客户端运行（`selftest` 用假客户端离线自检）。它验的是文档规格是否规定了正确行为，**不是模型是否照做**。

### 客户端验证状态

| 客户端 | 状态 | 说明 |
|---|---|---|
| Claude Code | 安装路径已验证 | 目录名与 `name` 一致、`references/` 相对路径可达；**触发与遵从未验证** |
| claude.ai 上传 | 打包格式已验证 | ZIP 根目录与条目分隔符已实测；**上传后的触发与遵从未验证** |
| Codex / Cursor / OpenClaw 等 | **未验证** | 对 `references/` 相对路径、`allowed-tools`、`description` 截断的处理各不相同，未实测前不承诺行为一致 |

### 启动

1. 说：`我要用一年时间改变这种状态，先给我留下一周的作业。`
2. 回答五问（现状 / 半年目标 / 每日可投入时长 / 工具 / 深耕领域），完成 10 道闭卷题定档位：A 需完整示例，B 需半成品，C 只需验收标准。
3. 一周后回传三行：`做完了：` / `卡在哪一步：` / `实际花了：`。回传不限格式。

门槛升高会导致中断；三周后作业即与真实生活脱节。

### 目录结构

```
ai-growth-coach-skill/
├── SKILL.md                  # 入口：模式路由 + 核心定义 + 6 条红线
├── references/
│   ├── method.md             # 索引：十二节各是什么、什么时候读
│   ├── method/               # 十二节正文（三引擎 × 12 层、5维5难×3档、周闭环 9 视角…）
│   ├── evidence.md           # 文献表、证据分级、争议与复制失败、待核实清单
│   ├── feedback.md           # 四层反馈语法、反噬检查、14 个场景话术
│   ├── modes.md              # 六模式完整规格：输入/逻辑/输出/边界
│   ├── sources.md            # 检索接口、查新、引文雪球、两条关键规则、中文文献
│   ├── prompts.md            # 10 个可复制提示词模板
│   └── pitfalls.md           # 15 条反模式 + 8 条硬约束 + 6 条红线
├── scripts/
│   ├── lit_search.py         # 文献检索、DOI 核验、批量核验、引文雪球（零依赖）
│   └── check_progress.py     # 账本规则校验器：schema/章节/周次/档位/偏差符号/断更天数
├── tests/                    # 86 条 unittest；manual_checks.py 做重复运行与边界扫查
├── templates/                # progress / weekly / decision / memory / calibration
├── examples/                 # 填写实例
├── evals/
│   ├── regression.md         # 60 条行为断言（6 模式 × 10）
│   ├── trigger-evals.md      # 27 条触发评测（待真实客户端跑）
│   ├── competitor-scan.md    # 同类仓库扫描的查询、候选与核对记录
│   ├── verification.md       # 验证数据：三种安装形态 / 重复 5 次 / 退出码矩阵
│   └── archive/              # 原始运行记录（dry-run-01、run-01）
├── docs/
│   ├── INDEX.md              # 文档导航与状态总表
│   └── HISTORY.md            # 变更历史、撤回记录与原始运行记录索引
└── .claude-plugin/marketplace.json
```

### 上下文成本

`SKILL.md` 常驻，`references/` 按模式加载：

| 文件 | 字符 | 约 token |
|---|---|---|
| `SKILL.md`（常驻） | 9,124 | 4,421 |
| `references/method.md`（索引） | 1,509 | 665 |
| `references/method/` 十二节（单次只读一节） | 692–10,825 | 413–6,429 |
| `references/evidence.md` | 26,681 | 12,592 |
| `references/modes.md` | 13,502 | 7,321 |
| `其余 references 四份合计` | 31,607 | 16,598 |

token 为估算：汉字按 0.75 token/字、其余字符按 4 字符/token（cl100k 一类 BPE 在中文上的经验值，误差约 ±15%）。单次成本按「常驻 `SKILL.md` + 本次读入的文件」计：`weekly` 约 5.7k（`modes.md` weekly 一节 + `feedback.md` 一节）、`research` 约 13k（`sources.md` + `method/04-research-engine.md`）、`decide` 约 12k（`modes.md` decide 一节 + `method/05-decision-engine.md`）、`express` 约 10k。拆分前 `method.md` 是 49,811 字符单文件（约 28k token），引到任意一节都要整读。

## 6. 详细历史

变更闭环、每轮验证、已撤回的数字与原始运行记录：[`docs/HISTORY.md`](docs/HISTORY.md)。逐篇文档的一句话说明与状态标注（当前有效 / 历史快照·结论已撤回 / 方法记录）：[`docs/INDEX.md`](docs/INDEX.md)。

## License

[MIT](LICENSE) © 2026
