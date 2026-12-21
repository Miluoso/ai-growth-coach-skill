# 文档导航

> 【当前有效】导航文件：状态标注与结论有效性截至 2026-12-21；任何一篇失效时先改本表。

## 统一背景

本仓库是一份 Agent Skill：`SKILL.md` 做模式路由，`references/` 放三引擎 × 十二层方法、六模式规格与文献证据，`scripts/` 放两个零依赖脚本（检索与账本校验），`tests/` 放 83 条离线断言。各篇文档共用的前提只在这里写一次。

**证据口径**：能在本机或 CI 用命令复现的记「自跑」；来自一手文献的记「引用」；缺凭据无法跑的记「未验证」。**术语**：`层` = 引擎内部的十二个子节；`维度` = 5 维决策 + 3 个横切维度；`模式` = `init / research / decide / express / weekly / review` 六个；`账本` = 工作目录里的 `growth-progress.md`；`断言` = `tests/` 里可执行的检查。

**一句话状态**：离线断言与 CI 有效；触发率与模型遵从度未验证（无真实客户端凭据）。

## 状态总表

| 文档 | 一句话 | 状态 |
|---|---|---|
| [README.md](../README.md) | 对外门面：定位、当前有效结果、方法与数据、评估与证伪、复现 | 【当前有效】 |
| [SKILL.md](../SKILL.md) | 入口：模式路由、核心定义、6 条红线 | 【当前有效】 |
| [references/method.md](../references/method.md) | 方法论索引：十二节各是什么、何时读、拆分理由 | 【当前有效】 |
| [references/method/01-problem.md](../references/method/01-problem.md) | 一、这套方法解决什么、不解决什么 | 【当前有效】 |
| [references/method/02-evidence-quick.md](../references/method/02-evidence-quick.md) | 一·补、循证基础速查（结论 + 证据等级） | 【当前有效】 |
| [references/method/03-engines-overview.md](../references/method/03-engines-overview.md) | 二、三引擎总览：互相供料的关系 | 【当前有效】 |
| [references/method/04-research-engine.md](../references/method/04-research-engine.md) | 三、调研记忆引擎十二层 | 【当前有效】 |
| [references/method/05-decision-engine.md](../references/method/05-decision-engine.md) | 四、决策训练引擎十二层；4.6 为决策档案格式 | 【当前有效】 |
| [references/method/06-expression-engine.md](../references/method/06-expression-engine.md) | 五、表达专修引擎十二层；5.6 为表达稿存放格式 | 【当前有效】 |
| [references/method/07-dimensions.md](../references/method/07-dimensions.md) | 六、5 维 × 5 难 × 3 档与三个领域专属五维 | 【当前有效】 |
| [references/method/08-weekly-loop.md](../references/method/08-weekly-loop.md) | 七、周闭环的九个视角 | 【当前有效】 |
| [references/method/09-cross-cutting.md](../references/method/09-cross-cutting.md) | 八、三个体系级横切维度：节律、度量、退出条件 | 【当前有效】 |
| [references/method/10-questioning.md](../references/method/10-questioning.md) | 九、贯穿全局的反问机制 | 【当前有效】 |
| [references/method/11-tools.md](../references/method/11-tools.md) | 十、工具与启动话术 | 【当前有效】 |
| [references/method/12-quotes.md](../references/method/12-quotes.md) | 十一、原话与改写对照 | 【当前有效】 |
| [references/evidence.md](../references/evidence.md) | 文献表、证据分级、争议与复制失败、待核实清单 | 【当前有效】 |
| [references/modes.md](../references/modes.md) | 六模式完整规格：输入、逻辑、输出、边界 | 【当前有效】 |
| [references/feedback.md](../references/feedback.md) | 四层反馈语法、反噬检查、14 个场景话术 | 【当前有效】 |
| [references/sources.md](../references/sources.md) | 检索接口、查新、引文雪球、两条关键规则、中文文献 | 【当前有效】 |
| [references/prompts.md](../references/prompts.md) | 10 个可复制提示词模板 | 【当前有效】 |
| [references/pitfalls.md](../references/pitfalls.md) | 15 条反模式 + 8 条硬约束 + 6 条红线 | 【当前有效】 |
| [templates/progress.md](../templates/progress.md) | 账本模板（11 个章节，schema 1） | 【当前有效】 |
| [templates/weekly.md](../templates/weekly.md) | 周作业模板 | 【当前有效】 |
| [templates/decision.md](../templates/decision.md) | 决策档案模板 | 【当前有效】 |
| [templates/memory.md](../templates/memory.md) | 记忆库模板 | 【当前有效】 |
| [templates/calibration.md](../templates/calibration.md) | 校准记录模板（Brier 与校准曲线） | 【当前有效】 |
| [examples/growth-progress.example.md](../examples/growth-progress.example.md) | 填好的账本实例（合成数据，含中断记录） | 【当前有效】 |
| [evals/verification.md](../evals/verification.md) | 验证数据：三种安装形态、重复 5 次、退出码矩阵、客户端运行器口径 | 【当前有效】 |
| [evals/competitor-scan.md](../evals/competitor-scan.md) | 同类仓库抽查：查询词、候选清单、逐项核对、局限 | 【当前有效】 |
| [evals/regression.md](../evals/regression.md) | 60 条行为断言（6 模式 × 10） | 【方法记录】只规定断言语义，不主张模型照做 |
| [evals/trigger-evals.md](../evals/trigger-evals.md) | 27 条触发评测（12 正例 / 10 负例 / 5 边界） | 【方法记录】用例已备，触发率未测 |
| [evals/archive/dry-run-01.md](../evals/archive/dry-run-01.md) | 首次完整走查，18 处断点 | 【历史快照·结论已撤回】18 处断点已于 2026-12-13 全部闭环，保留作「41 处」的计数出处 |
| [evals/archive/run-01.md](../evals/archive/run-01.md) | 回归运行 01：47/60 → 60/60 | 【历史快照·结论已撤回】47/60 为修复前数值，2026-12-13 复核为 60/60 |
| [docs/HISTORY.md](HISTORY.md) | 变更闭环、时间线、撤回记录、原始运行记录索引 | 【方法记录】不主张当前结论 |
| [docs/INDEX.md](INDEX.md) | 本文件 | 【当前有效】 |

代码文件（`scripts/`、`tests/`）以运行结果为准，不设状态标注。

## 建议阅读顺序

1. [README.md](../README.md) —— **主结论**：定位、当前有效结果、方法与数据、评估与证伪、复现。
2. [evals/verification.md](../evals/verification.md) —— **主结论的证据**：每个自跑数字的条件、命令与结果。
3. [SKILL.md](../SKILL.md) → [references/method.md](../references/method.md) —— 方法与规格。
4. [references/evidence.md](../references/evidence.md) —— **证伪记录**：争议、复制失败、待核实清单；证伪与失败另见 [evals/competitor-scan.md](../evals/competitor-scan.md) 与 [evals/archive/](../evals/archive/)。
5. [docs/HISTORY.md](HISTORY.md) —— 变更与撤回记录：哪些数字被撤回、原因与替代。
6. [README.md](../README.md) §3「状态文件与合规」与 [.gitignore](../.gitignore) —— **数据合规**：用户数据边界、仓库不入库清单、文献层的处理方式。

## 维护规则

- 内容主体在 `references/method/`（十二节，按需只读一节）；原理层全部指向 `references/evidence.md`。
- 新增维度前须回答「挂在哪条证据上」，挂不上则不增。
- 改 `SKILL.md` 的语气不影响 `references/` 内的机制；改机制要同步 `tests/` 的断言与 README 的派生数字（`tests/test_docs.py` 会核对条数、字符数与链接）。
- 仓库只保留最新产物；已撤回的数字记入 [HISTORY.md](HISTORY.md) 的撤回记录，不再写回正文。
