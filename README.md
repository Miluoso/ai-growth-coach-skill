# AI Growth Coach · AI 成长教练

![tests](https://github.com/Miluoso/ai-growth-coach-skill/actions/workflows/tests.yml/badge.svg)

用 AI 在一年内长出一项可验证的能力，而不是累积阅读量。

标准 Agent Skill（`SKILL.md` + `references/`），中文，MIT。适用于 Claude Code、claude.ai 及一切兼容 Agent Skills 规范的客户端。

**AI 可以替你跑，不能替你长。**

**已知边界**：本技能的行为规格可机械校验（78 条离线测试 + CI），但**触发率与模型遵从度未在任何真实客户端实测**；`evals/` 里的 60 条行为断言与 27 条触发评测（12 正例 / 10 负例 / 5 边界）目前验的是"规格是否规定了正确行为"，不是"模型是否照做"。实测数据补上之前，不宣称已验证。

---

## 一、证据

下表每一项都可在 [`references/evidence.md`](references/evidence.md) 查到出处、证据等级与适用边界。

| 数据 | 出处 | 对本 skill 的含义 |
|---|---|---|
| 练习阶段 +48%（直接给答案）/ +127%（只给提示）；撤掉 AI 后闭卷考 **−17% / ≈0** | Bastani et al. 2025, *PNAS* 122(26)，n≈1000，三臂 RCT | 直接给答案在无 AI 时产生负迁移；收益来自"只给提示"的设计 |
| 主观感受与实测成绩符号相反 | 同上 | 不能用"感觉学会了"作为进度指标 |
| 专用 AI tutor 组学习增益 0.63–1.3σ，用时更短 | Kestin et al. 2025, *Scientific Reports* 15:17458，n=194 | 中介变量是提问方式，不是模型能力 |
| 83% 的 LLM 使用者无法引用自己刚写的文章，文章所有权感最低 | Kosmyna et al. 2025, arXiv:2506.08872，n=54，**预印本** | 生成不等于内化；必须由本人重写 |
| 反馈平均 d=0.41，但 **38% 的反馈干预降低表现** | Kluger & DeNisi 1996, *Psychological Bulletin*，607 个效应量 | 反馈需规定层级（任务/过程/自我调节），否则把注意力引向自我 |
| 自我解释诱导 g=0.55，跨年龄学科稳健 | Bisra et al. 2018, *Educational Psychology Review* | 反问模板的量化依据 |
| 实施意图（if-then）d=0.65 | Gollwitzer & Sheeran 2006，94 项检验 | 每条周作业配一句 if-then |
| 刻意练习解释方差：教育 4%、职业 <1% | Macnamara et al. 2014, *Psychological Science*，88 项研究 | 不押时长，押可交付循环 |
| 远迁移 small or null | Sala et al. 2019 二阶元分析 | 不承诺跨领域自动生效 |
| MOOC 完课率长期 <10%，第一周为流失高峰 | 多来源 | 只交付一周作业，不交付年度计划 |

---

## 二、三个引擎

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

三引擎构成回路，缺任一环即变形：只有调研成为收藏癖，只有决策成为经验主义，只有表达成为空话。月度复盘的首要任务是**找失衡**，不是总结进步。

---

## 三、安装

| 方式 | 命令 |
|---|---|
| Claude Code 个人级 | `git clone https://github.com/Miluoso/ai-growth-coach-skill.git ~/.claude/skills/ai-growth-coach` |
| Claude Code 项目级 | `git clone https://github.com/Miluoso/ai-growth-coach-skill.git .claude/skills/ai-growth-coach` |
| 插件市场 | `/plugin marketplace add Miluoso/ai-growth-coach-skill` |
| claude.ai | 将文件夹重命名为 `ai-growth-coach` 后打 ZIP（ZIP 根目录必须是该文件夹），在 Customize → Skills 上传 |

`SKILL.md` 的 `name` 为 `ai-growth-coach`，**目标目录名必须与之一致**，仓库名可不同。

claude.ai 上传用的 ZIP 需满足两条：根目录是 `ai-growth-coach/`、条目不使用反斜杠。Windows 的「发送到 → 压缩文件夹」会写成反斜杠，用 Python 打包可避免：

```bash
python -c "import shutil; shutil.make_archive('ai-growth-coach','zip','.','ai-growth-coach')"
```

`description` 长 194 字符（按 YAML 解析后的值计），低于规范与 [claude.ai 帮助中心](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) 现行的 1,024 上限（该页 2026-12 前写 200，按旧口径同样不截断），**任何客户端都不会截断**。内容依次是 14 个中文触发词、排除条件、5 个英文触发词、3 个典型问法。

### 客户端验证状态

| 客户端 | 状态 | 说明 |
|---|---|---|
| Claude Code | 安装路径已验证 | 目录名与 `name` 一致、`references/` 相对路径可达；**触发与遵从未验证** |
| claude.ai 上传 | 打包格式已验证 | ZIP 根目录与条目分隔符已实测；**上传后的触发与遵从未验证** |
| Codex / Cursor / OpenClaw 等 | **未验证** | 三者对 `references/` 相对路径、`allowed-tools`、`description` 截断的处理各不相同，未实测前不承诺行为一致 |

### 上下文成本

`SKILL.md` 常驻，`references/` 按模式加载：

| 文件 | 字符 | 约 token |
|---|---|---|
| `SKILL.md`（常驻） | 9,124 | 4,421 |
| `references/method.md`（索引） | 1,450 | 637 |
| `references/method/` 十二节（单次只读一节） | 682–10,815 | 408–6,424 |
| `references/evidence.md` | 25,409 | 12,105 |
| `references/modes.md` | 13,473 | 7,303 |
| `其余 references 四份合计` | 31,274 | 16,452 |

token 为估算：汉字按 0.75 token/字、其余字符按 4 字符/token（cl100k 一类的 BPE 在中文上的经验值，误差约 ±15%）。单次成本按"常驻 `SKILL.md` + 本次读入的文件"计：`weekly` 约 5.7k（`modes.md` weekly 一节 + `feedback.md` 一节）、`research` 约 13k（`sources.md` + `method/04-research-engine.md`）、`decide` 约 12k（`modes.md` decide 一节 + `method/05-decision-engine.md`）、`express` 约 10k。拆分前 `method.md` 是 49,811 字符单文件（约 28k token），引到任意一节都要整读。

---

## 三·五、与同类项目的差异

GitHub 上做学术类 Agent Skill 的仓库很多，本项目**在文献检索这一层不占优势**。抽查记录（查询词、候选清单、逐项核对、局限）见 [`evals/competitor-scan.md`](evals/competitor-scan.md)。

| 能力 | 本项目 | 抽查的同类仓库 |
|---|---|---|
| 多源文献检索 | 有（7 个接口） | **有，且部分更细**（字段级引用核验、接 Zotero） |
| 引文扩展 | 有（`--snowball`，前向/后向/两跳） | **有**（citation chasing、`cited_by` 前向） |
| DOI 核验 | 有，且写进流程强制步骤 | 有 |
| 个人校准（预测—实测、Brier、ABAB 撤除设计） | 有 | 未见 |
| 跨月状态账本（周次连续、DoD 四档、断更阶梯） | 有 | 未见 |
| 三引擎闭环（调研→决策→表达，按失衡排作业） | 有 | 未见 |
| 论文写作 / 系统综述流水线 | 无 | 有，且更细 |

结论：检索能力是必要配置，不是差异。差异只在**检索之后**——把结论变成可结算的预测、把跨月记录变成可校验的账本、把三个引擎按失衡排成每周作业。做论文请用同类仓库；做「一年内长出可验证能力」用这个。

## 三·六、可运行的校验

文档里的规则如果有代码对应，就不再需要"相信作者"。三条命令各自带退出码：

```bash
python -m unittest discover -s tests -t . -v                          # 78 条
python scripts/check_progress.py examples/growth-progress.example.md    # 账本规则
python scripts/lit_search.py "retrieval practice" --limit 3             # 检索可用性
```

CI 在每次推送与 PR 上跑这些检查（`.github/workflows/tests.yml`）：Python 3.11/3.12 × Ubuntu/Windows 各一轮测试与账本校验，另加三项只在 CI 做的检查——复制成别的目录名后测试仍须通过、claude.ai 的 ZIP 根目录与条目分隔符合规、`description` ≤ 200 字符且含必含触发词。

| 命令 | 覆盖什么 | 失败时 |
|---|---|---|
| `unittest` | URL 单次编码（`%22` 不出现 `%2522`）、检索全失败退出码 1 / 部分失败 3、账本周次连续、偏差符号、断更天数、文档字符数与链接一致性 | 非 0 退出 |
| `check_progress.py` | schema 版本、11 个必备章节、两梯子取值域、周次连续、DoD 四档符号、偏差带符号、断更天数与起止一致、迁移记录 | 非 0 退出 |
| `lit_search.py` | 数据源连通 | 全失败 1，部分失败 3 |

`evals/regression.md` 的 60 条断言与 `evals/trigger-evals.md` 的 27 条触发用例由 `tests/client_eval.py` 驱动真实客户端运行（`selftest` 用假客户端离线自检；实跑需要已登录的 Claude Code 或 `ANTHROPIC_API_KEY`）。它验的是文档规格是否规定了正确行为，**不是模型是否照做**——真实触发与遵从尚未验证。已闭合的缺口记在 [`evals/change-log.md`](evals/change-log.md)。

---

## 四、开始

1. 说：`我要用一年时间改变这种状态，先给我留下一周的作业。`
2. 回答五问（现状 / 半年目标 / 每日可投入时长 / 工具 / 深耕领域），完成 10 道闭卷题测定档位：A 需完整示例，B 需半成品，C 只需验收标准。
3. 一周后回传三行：

```
做完了：
卡在哪一步：
实际花了：
```

回传不限格式。门槛升高会导致中断，三周后作业即与真实生活脱节。

---

## 五、六个模式

| 触发语 | 模式 | 产出 |
|---|---|---|
| 想用一年改变 / 总是坚持不下来 | `init` | 领域、DoD、档位、第一周作业 |
| 看到有人说… / 这个说法对不对 / 有没有研究支持 | `research` | 综述与原始论文、DOI 核验、证据等级、争议与边界 |
| 要不要换工作 / 该选 A 还是 B | `decide` | 5×5 分析、押注记录、最坏情况与退出条件 |
| 这篇怎么写 / 我说不明白 | `express` | 骨架、本人重写、外行追问 |
| 这周做什么 / 我做完了 / 我没做完 | `weekly` | 四层反馈、按失衡排下一周 |
| 这个月怎么样 / 好像没进步 | `review` | DoD 对账、校准偏差、撤脚手架 |

---

## 六、状态文件

在工作目录读写 `growth-progress.md`（不在 skill 目录内，避免更新覆盖）。记录十一项：基本信息与档位 · DoD 清单 · 当前进度 · 每周历史 · 待解决卡点 · 校准记录（预测 vs 实际）· 无 AI 基线 · 迁移矩阵 · 月度复盘 · 断更记录 · 迁移记录。

两条硬规则：**追加不覆盖**、**周次连续**（断更也记）。

模板 [`templates/progress.md`](templates/progress.md)　填好的实例 [`examples/growth-progress.example.md`](examples/growth-progress.example.md)。

实例包含中断、未完成与"本月进展有限"的记录。状态文件是证据，不是作品集。

---

## 七、目录结构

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
├── tests/                    # 78 条 unittest；manual_checks.py 做重复运行与边界扫查
├── templates/                # progress / weekly / decision / memory / calibration
├── examples/                 # 填写实例
├── evals/
│   ├── regression.md         # 60 条行为断言（6 模式 × 10）
│   ├── trigger-evals.md      # 27 条触发评测（待真实客户端跑）
│   ├── competitor-scan.md    # 同类仓库扫描的查询、候选与核对记录
│   ├── change-log.md         # 已闭环的规格缺口（正向计数 41）
│   ├── verification.md       # 验证数据：三种安装形态 / 重复 5 次 / 退出码矩阵
│   └── archive/              # 原始运行记录（dry-run-01、run-01）
└── .claude-plugin/marketplace.json
```

---

## 八、FAQ

**Q1　为什么不给年度计划？**
年度计划依赖当前未知的信息（可投入时长、卡点位置、兴趣稳定性），且一次性拉满认知负荷，第一周即超载。做法是定"这一年要长出的三样东西"，只交付第一周。一年 = 52 次可交付循环。

**Q2　为什么必须本人重写一遍？**
生成效应与教别人效应指向同一机制：只有主动生成的内容可提取。且 83% 的 AI 使用者无法引用自己刚写的内容（预印本，n=54）。未经本人复述的内容不构成理解。

**Q3　断更如何处理？**
不提。漏一天不算（Lally et al. 2010，中位 66 天形成自动化，偶尔漏一天不显著损害）。连续漏两次将任务降至最小动作，**且永不补作业**。

**Q4　如何验证真的学会？**
三项指标，均不依赖自评：**闭卷自测**（每月抽 5 条记忆，合卷作答）；**无 AI 基线**（每月一次全程不用 AI 完成同类任务，记录用时与质量）；**校准记录**（判断前写把握度，事后对账，计算带符号偏差）。

**Q5　引用的研究可靠吗？**
每条标注证据等级（RCT / 元分析 / 综述 / 横断面 / 预印本 / 观点）。`evidence.md` 设专节记录争议与复制失败，并列出**待核实清单**，标明未能核到一级来源的数字。发现问题请开 issue。

**Q6　能查到最新论文吗？**
英文文献可靠。`scripts/lit_search.py` 为零依赖脚本，内置 7 个免费接口：OpenAlex（跨学科发现）、Crossref（DOI 核验、ISSN 目录）、PubMed、Europe PMC（医学）、arXiv（预印本）、bioRxiv、medRxiv（生命科学最新）。开放版全文另走 Unpaywall。

```bash
python scripts/lit_search.py "retrieval practice" --limit 10          # 话题检索
python scripts/lit_search.py --verify 10.1037/0003-066x.43.8.627      # DOI 核验
python scripts/lit_search.py --recent 7 --baseline arxiv              # 追新
python scripts/lit_search.py --snowball 10.1111/j.1467-9280.2006.01693.x --limit 8   # 引文雪球
```

**引文雪球**补的是关键词检索的结构性缺口：跨学科、跨年代、术语变迁时，"作者用的词"与"你搜的词"不一致，关键词检索必然漏。前向（`--direction fwd`，谁引用了它）用于判断结论是否仍成立，后向（`back`，它引用了谁）用于找源头。引文网络取不到不引用它的平行研究与尚未被引的新论文，那两类仍靠关键词检索与 `--recent`。

两条关键规则：**短语必须整体加引号**（否则被拆成词，命中无关领域）；**Crossref 不能当搜索引擎**（忽略引号、按被引排序）。因此流程强制"找到 DOI 后要 `--verify`"，而非"问了即算"。

中文文献：有 DOI 的中文期刊可按 ISSN 翻 Crossref 目录（《心理学报》ISSN 0439-755X，库内 2404 条），标题被英文化，只支持按 ISSN 或英文标题检索。无 DOI 期刊不在覆盖范围。详见 [`references/sources.md`](references/sources.md)。

内容为中文，`description` 含中英触发词。领域术语保留原文（元分析、合意困难、Protégé Effect），因检索与核验依赖这些词。

---

## 九、不做的事

- 不承诺跨领域自动生效——远迁移在严格控制下接近零（Sala et al. 2019）
- 不承诺学完即变强
- 不承诺零投入有结果
- 不代写——不为用户生成任何提交物

## 十、修改指引

- 内容主体在 `references/method/`（十二节，按需只读一节），原理层全部指向 `references/evidence.md`
- 新增维度前须回答"挂在哪条证据上"，挂不上则不增
- 修改 `SKILL.md` 语气不影响 `references/` 内机制

## License

[MIT](LICENSE) © 2026
