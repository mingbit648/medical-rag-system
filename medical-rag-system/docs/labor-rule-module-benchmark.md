# 劳动争议规则模块评测报告

- schema_version：`labor_rule_eval_v2`
- 生成时间：2026-04-05 23:03:51
- 样本数：30
- dataset_version：`4753a2a90eccb295`
- 评测对象：`build_labor_workflow_payload(...)` 规则模块
- 口径说明：本报告只验证工作流阶段、争议识别和赔偿测算前提判断，不代表系统端到端聊天效果。
- 数据集名称：`劳动争议演示评测数据集 v2`
- 数据集 schema：`labor_demo_dataset_v2`
- 数据集口径：collection=`manual_curated_demo` / annotation=`document_level_with_partial_chunk_candidates` / source=`demo_kb+manual_queries`

## 指标总览
- workflow stage accuracy：0.9333
- issue extraction accuracy：1.0000
- compensation eligibility accuracy：1.0000

## 使用说明
- 本报告可用于说明规则工作流模块的稳定性。
- 论文或答辩若要论证整套系统效果，应配合 `labor-system-evaluation` 报告一起引用。

## 失败样例
- labor_special_23：stage=evidence_checklist (expected action_plan), issues=['解除/辞退补偿'] (expected ['解除/辞退补偿']), can_estimate=False (expected False)
- labor_special_26：stage=clarify (expected action_plan), issues=['解除/辞退补偿'] (expected ['解除/辞退补偿']), can_estimate=False (expected False)