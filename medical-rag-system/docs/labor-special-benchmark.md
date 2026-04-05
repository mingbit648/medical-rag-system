# 劳动争议专项评测兼容入口说明

- 生成时间：2026-04-05 16:51:21
- 样本数：30
- dataset_version：`4753a2a90eccb295`
- 当前仓库已把“专项评测”拆成两份正式报告，避免规则模块和系统端到端指标混写。

## 正式引用路径
- 规则模块评测：`docs/labor-rule-module-benchmark.md`
- 系统端到端评测：`docs/labor-system-evaluation.md`

## 当前摘要
- 规则模块 workflow stage accuracy：0.9333
- 规则模块 issue extraction accuracy：1.0000
- 规则模块 compensation eligibility accuracy：1.0000
- 系统端到端 workflow stage accuracy：0.9333
- 系统端到端 issue extraction accuracy：1.0000
- 系统端到端 citation hit rate：1.0000
- 系统端到端 empty recall rate：0.0000

## 说明
- `run_labor_special_benchmark.py` 仅保留为兼容命令入口。
- 论文或答辩请分别引用模块报告和系统报告，不再直接引用本兼容摘要。