# 变更闭环记录

> 只记**已经闭合**的规格缺口与机制变更，按正向计数。逐条的失败过程不在这里——原始运行记录在 `evals/archive/`。
>
> 读取顺序：想知道"现在有什么"，看本文件；想知道"当时怎么发现"，看 `archive/`。

## 累计

| 类别 | 数量 | 说明 |
|---|---|---|
| 规格缺口闭环 | 41 | 18（首次走查）+ 13（回归运行 01）+ 10（参数校验与失败语义）；下方第一节 13 行相加即 41 |
| 机制级新增 | 9 | 见下表「机制」部分 |
| 结构级修正 | 12 | 下方第三节逐条列出，共 12 条 |

## 一、规格缺口（41 处，去重后按主题归并）

| 主题 | 处数 | 落点 |
|---|---|---|
| 出题、判分与档位判定 | 5 | `modes.md` init 第 0–1 步；`templates/progress.md` 判据 |
| 降载与升载的取整规则 | 4 | `modes.md` weekly 第 5 步 + 边界表 |
| 两个梯子的语义区分（脚手架 / 强度） | 1 | `modes.md`、`templates/progress.md`、`SKILL.md` 统一表述 |
| 决策未覆盖的情形（已决定、紧急、无观察结果、拒写最坏情况） | 5 | `modes.md` decide 处理逻辑与边界表 |
| 表达未覆盖的情形（压缩、去 AI 味、没时间、专业化） | 4 | `modes.md` express 边界表 |
| 初始化未覆盖的情形（工具受限、直接要方向） | 2 | `modes.md` init 边界表 |
| 用户自带文献的处理 | 1 | `modes.md` research 边界表 |
| 状态文件的隐私与版本 | 2 | `templates/progress.md` 自检段 + `schema` 与迁移记录 |
| 首次复盘样本不足、DoD 打分口径 | 2 | `modes.md` review 第 0 步与盲评规则 |
| 断更阶梯与恢复方式 | 2 | `modes.md` weekly 边界表、`pitfalls.md` 边界 2 |
| 决策档案缺失与到期提醒 | 2 | `templates/decision.md`、`progress.md` 索引 |
| 表达稿存放位置 | 1 | `method.md` 5.6、`progress.md` 文件约定 |
| 参数校验与失败语义（空查询、limit、年份、429 限流、雪球/ISSN 无结果、批量核验读不到文件） | 10 | `scripts/lit_search.py` main 开头的校验块与各分支退出码 |

## 二、机制级新增（9 项）

| 机制 | 位置 | 解决的失效 |
|---|---|---|
| 引文雪球（前向/后向/两跳） | `scripts/lit_search.py --snowball` | 关键词检索覆盖不到术语变迁与跨年代文献 |
| 批量 DOI 核验 | `scripts/lit_search.py --verify-file` | 文献表无法整体复核 |
| 查新分层（全学科 / arXiv / bioRxiv / medRxiv） | `scripts/lit_search.py --recent --baseline` | "最新论文"只能人工刷 |
| Brier 分数与校准曲线 | `templates/calibration.md` | 带符号偏差跨月不可比 |
| ABAB 撤除设计（四项指标） | `modes.md` review | 无法区分"流程有效"与"人在动" |
| DoD 盲评（先写标准、去标识、延迟 7 天） | `modes.md` review | 自评系统性偏乐观 |
| 年度成功标准（四条判据） | `modes.md` review | DoD 只到任务级，答不了"这一年算不算成" |
| 账本规则校验器 | `scripts/check_progress.py` | 规则只写在文档里，没人能机械核对 |
| 文档一致性测试 | `tests/test_docs.py` | 同一数字在三处不同、引用了不存在的文件 |

## 三、结构级修正（12 处）

frontmatter 字段合规 · description 长度在三处文档统一为同一实测值（当时 379 字符，2026-12-13 复审压缩到 194 字符，不再被任何客户端截断）· 4 个文件去掉 BOM · Windows 压缩包反斜杠条目 · marketplace owner 改为真实账号 · 相对链接全部可达 · `templates/memory.md` 纳入引用检查 · `_q()` 死代码接入主流程 · OpenAlex 短语单次编码（`%22` 不出现 `%2522`）· 检索全失败时退出码 1、部分失败 3 · README 同类对比改为可复核表述

## 四、原始运行记录

| 文件 | 内容 |
|---|---|
| [`archive/dry-run-01.md`](archive/dry-run-01.md) | 首次完整走查，18 处断点 |
| [`archive/run-01.md`](archive/run-01.md) | 回归运行 01：规格符合性 47/60 → 修复后 60/60 |

两份都保留，因为删掉它们等于让「41」这个数字失去出处。

## 2026-12-13 · 按外部审查修订

| 项 | 原状态 | 现状态 |
|---|---|---|
| `description` | 379 字符，claude.ai 截断到 200，英文触发词与典型问法丢失 | 194 字符，任何客户端不截断；14 个中文触发词 + 5 个英文触发词 + 3 个典型问法 |
| TLS | `STRICT_TLS = False`，证书校验失败时静默降级（只打一行警告） | 默认严格校验；只有 `--insecure` 或 `LIT_SEARCH_INSECURE=1` 才降级，且警告写明结果可能被篡改 |
| 测试条数自检 | 三处文档各写一个数，靠人工同步 | 新增断言：README 与 SKILL.md 里的条数必须等于 `def test_` 实际数量 |
| 周闭环收尾 | `check_progress.py` 是"可用"，可跳过 | weekly/review 的收尾必跑，失败则不得生成下周作业 |
| `method.md` | 49,811 字符单文件，任一模式都要整读 | 拆成 12 个分节文件 + 索引；research 只读 1 节 |

## 2026-12-20 · 全仓口径核对

| 项 | 原状态 | 现状态 |
|---|---|---|
| 派生数字 | method 索引 12 行字符数、research 单次成本、触发评测条数、账本项数、change-log 计数各有一处旧值 | 全部按实测重算；新增 4 条跨文件断言防漂移 |
| 术语 | 引擎子节在 method.md 与 evidence.md 里被称作「维度」，与 5 维决策、3 个横切维度混用 | 统一为「十二层」；维度只用于 5 维与 3 个横切维度 |
| 版本号 | SKILL.md `1.0`，marketplace `1.0.0` | 统一为 `1.0.0` |
