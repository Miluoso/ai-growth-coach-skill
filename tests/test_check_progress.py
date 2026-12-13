#!/usr/bin/env python3
"""账本规则校验器的测试：每条规则都要有一个故意写坏的样例。

    python -m unittest discover -s tests -t . -v
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import check_progress as cp  # noqa: E402

GOOD = """# 账本

```yaml
schema: 1
```

## 一、基本信息

| 项 | 内容 |
|---|---|
| 当前周次 | 第 2 周 |

### 档位记录

| 领域 | 脚手架档 | 强度档 |
|---|---|---|
| 认知科学 | B | 教练 |

## 二、DoD（完成定义）

| DoD | 档 | 证据 |
|---|---|---|
| DoD 1 | ✅ | 录音 3 分钟 |

## 三、当前进度

| 项 | 状态 |
|---|---|
| 周次 | 1 |

## 四、历史记录

| 周次 | 日期区间 | 引擎 |
|---|---|---|
| W1 | 3/2–3/8 | 调研 |
| W2 | 3/9–3/15 | 决策 |

## 五、待解决卡点

| # | 卡点 |
|---|---|
| 1 | 读英文论文卡术语 |

## 六、校准记录

| 日期 | 预测（把握度） | 偏差 |
|---|---|---|
| 3/23 | 讲清 4 条（80%） | +20pp |

## 七、无 AI 基线

| 日期 | 任务 |
|---|---|
| 3/23 | 读综述 |

## 八、迁移矩阵

| 原则 | 情境 1 |
|---|---|
| 让提取变难 | 合卷作答 |

## 九、月度复盘

### 3 月

- 完成率 58%

## 十、断更记录

| 起 | 止 | 天数 |
|---|---|---|
| 3/17 | 3/20 | 4 |

## 十一、迁移记录

| 日期 | 旧 schema | 新 schema |
|---|---|---|
| 3/30 | 1 | 1 |
"""


class TestRules(unittest.TestCase):
    def test_good_file_passes(self):
        r = cp.check(GOOD)
        self.assertEqual(r.errors, [], r.errors)
        self.assertEqual(r.warns, [], r.warns)

    def test_r1_missing_schema(self):
        r = cp.check(GOOD.replace("schema: 1\n", ""))
        self.assertTrue(any("R1" in e for e in r.errors), r.errors)

    def test_r2_missing_section(self):
        r = cp.check(GOOD.replace("## 八、迁移矩阵", "## 八、别的"))
        self.assertTrue(any("迁移矩阵" in e for e in r.errors), r.errors)

    def test_r4_week_gap(self):
        broken = GOOD.replace("| W2 | 3/9–3/15 | 决策 |", "| W3 | 3/9–3/15 | 决策 |")
        r = cp.check(broken)
        self.assertTrue(any("R4" in e for e in r.errors), r.errors)

    def test_r4_week_not_start_at_one(self):
        broken = GOOD.replace("| W1 | 3/2–3/8 | 调研 |\n", "")
        r = cp.check(broken)
        self.assertTrue(any("R4" in e for e in r.errors), r.errors)

    def test_r6_unsigned_deviation(self):
        broken = GOOD.replace("+20pp", "20pp")
        r = cp.check(broken)
        self.assertTrue(any("R6" in e for e in r.errors), r.errors)

    def test_r7_days_mismatch(self):
        broken = GOOD.replace("| 3/17 | 3/20 | 4 |", "| 3/17 | 3/20 | 9 |")
        r = cp.check(broken)
        self.assertTrue(any("R7" in e for e in r.errors), r.errors)

    def test_r8_missing_migration_table(self):
        broken = GOOD.split("## 十一、迁移记录")[0]
        r = cp.check(broken)
        self.assertTrue(any("R8" in e for e in r.errors), r.errors)

    def test_template_mode_tolerates_blanks(self):
        r = cp.check(GOOD, is_template=True)
        self.assertEqual(r.errors, [])


class TestRepoFiles(unittest.TestCase):
    """仓库里自带的模板与示例必须通过校验——它们是用户第一次照着抄的东西。"""

    def test_template_passes(self):
        with open(os.path.join(ROOT, "templates", "progress.md"), encoding="utf-8") as f:
            r = cp.check(f.read(), is_template=True)
        self.assertEqual(r.errors, [], r.errors)

    def test_example_passes(self):
        with open(os.path.join(ROOT, "examples", "growth-progress.example.md"), encoding="utf-8") as f:
            r = cp.check(f.read())
        self.assertEqual(r.errors, [], r.errors)


if __name__ == "__main__":
    unittest.main(verbosity=2)
