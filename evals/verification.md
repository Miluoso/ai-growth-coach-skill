# 验证数据

> 两份可复核的运行数据：**测试套件在不同安装形态下的结果**，以及**命令行边界输入的退出码矩阵**。
>
> 复跑：`python tests/manual_checks.py runs` 与 `python tests/manual_checks.py robust`。

## 一、测试套件（59 条，离线，不需网络）

### 同目录重复 5 次

| 次 | 用例 | 跳过 | 结果 | 耗时 |
|---|---|---|---|---|
| 1 | 59 | 0 | OK | 1.03 s |
| 2 | 59 | 0 | OK | 1.06 s |
| 3 | 59 | 0 | OK | 1.02 s |
| 4 | 59 | 0 | OK | 1.13 s |
| 5 | 59 | 0 | OK | 1.17 s |

中位耗时 1.06 s，极差 0.15 s。5/5 通过，无偶发失败。

### 三种安装形态（关键：不依赖克隆目录名）

| 形态 | 目录名 | 用例 | 跳过 | 结果 |
|---|---|---|---|---|
| README 装法，无 `.git` | `ai-growth-coach` | 59 | 1 | OK |
| 任意目录名，带 `.git` | `random-name-xyz` | 59 | 0 | OK |
| 中文 + 空格目录名，无 `.git` | `我的技能 clone` | 59 | 1 | OK |

跳过的 1 条是 git 索引检查（`test_templates_are_tracked`），它只在 `.git` 存在时有意义；其余 55 条在任何目录名下都必须通过。

**这一栏是为了防住一个已经发生过的 bug**：早期测试里写着 `assertEqual(os.path.basename(ROOT), "ai-growth-coach-skill")`，与 README 的"仓库名可不同"直接冲突——把仓库 clone 成 `ai-growth-coach`（README 推荐做法）或 CI 检出到随机路径，整轮测试就会红。现在的断言只查 `SKILL.md` 的 `name` 与 `.claude-plugin/marketplace.json` 的 plugin name 是否一致，不碰文件系统目录名。

### Python 版本

| 版本 | 用例 | 结果 |
|---|---|---|
| 3.11.9 | 59 | OK |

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
| `--snowball 垃圾种子` | 1 | 雪球没结果 | 查不到 |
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
| `unittest` | Python 3.11 / 3.12 × Ubuntu / Windows | 59 条测试、账本校验器（模板 + 示例，`--strict`）、CLI 帮助可用 |
| `packaging` | Ubuntu | 复制成别的目录名后测试仍通过；ZIP 根目录为 `ai-growth-coach/` 且条目不含反斜杠；`description` 长度与前 200 字符含触发词 |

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
