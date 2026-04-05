# 劳动争议系统端到端评测报告

- schema_version：`labor_system_eval_v2`
- 生成时间：2026-04-05 20:29:45
- 样本数：12
- dataset_version：`cd54c7b43d95d4df`
- 知识库：`默认知识库` / `kb_077e2c08aad1`
- corpus_version：`5ac8363f8d59ae83`
- chunk_strategy_version：`law_structured_v1`
- 评测对象：真实 `/api/v1/chat/sessions/{session_id}/messages` 会话链路
- 口径说明：本报告验证系统端到端阶段识别、争议点输出、赔偿测算前提和引用命中，不等同于离线四组检索对比实验。
- 子集说明：本次仅抽样前 `12` / `95` 条样本，用于 smoke 验证，不替代完整留档评测。
- 运行模式：`演示优先` / embedding(config)=`hash` / rerank(config)=`heuristic`
- embedding 实际生效：`hash` / `hash-256` / fallback=`False`
- rerank 实际生效：`heuristic` / `heuristic` / fallback=`False`

## 指标总览
- workflow stage accuracy：1.0000
- issue extraction accuracy：1.0000
- compensation eligibility accuracy：1.0000
- citation hit rate：1.0000
- citation top1 hit rate：0.0000
- citation reference rate：1.0000
- citation precision@3：0.4166
- exact chunk hit@3：n/a (0 labeled cases)
- empty recall rate：0.0000
- avg retrieval ms：222.80
- avg generation ms：21129.40
- avg total ms：21400.17

## 使用说明
- 本报告用于答辩和论文里的系统级证据，不应和规则模块评测混写。
- `citation hit rate` 只说明至少命中相关文档，不等于引用精准，因此应同时看 `citation precision@3`。

## 人工抽检建议样本
- paper_labor_001：引用精度较低，建议人工核对 / stage=issue_identification / citation_precision@3=0.3333 / query=未签劳动合同可以主张哪些权利
- paper_labor_002：引用精度较低，建议人工核对 / stage=issue_identification / citation_precision@3=0.3333 / query=请问未签劳动合同可以主张哪些权利
- paper_labor_003：引用精度较低，建议人工核对 / stage=issue_identification / citation_precision@3=0.3333 / query=我想确认一下，未签劳动合同可以主张哪些权利
- paper_labor_006：引用精度较低，建议人工核对 / stage=action_plan / citation_precision@3=0.3333 / query=公司没签劳动合同又把我辞退了，维权路径怎么走
- paper_labor_007：引用精度较低，建议人工核对 / stage=action_plan / citation_precision@3=0.3333 / query=请问公司没签劳动合同又把我辞退了，维权路径怎么走
- paper_labor_008：引用精度较低，建议人工核对 / stage=action_plan / citation_precision@3=0.3333 / query=我想确认一下，公司没签劳动合同又把我辞退了，维权路径怎么走
- paper_labor_009：引用精度较低，建议人工核对 / stage=action_plan / citation_precision@3=0.3333 / query=如果按我的情况，公司没签劳动合同又把我辞退了，维权路径怎么走
- paper_labor_011：引用精度较低，建议人工核对 / stage=compensation_estimate / citation_precision@3=0.3333 / query=经济性裁员的经济补偿怎么算

## 失败样例
- 无