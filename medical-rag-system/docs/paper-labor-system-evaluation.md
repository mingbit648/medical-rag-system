# 劳动争议系统端到端评测报告

- schema_version：`labor_system_eval_v2`
- 生成时间：2026-04-06 11:31:36
- 样本数：117
- dataset_version：`d4d338ffbe7a3ada`
- 知识库：`劳动争议论文语料库` / `kb_b7f8dff8fb58`
- corpus_version：`1cdd9b0136a24c77`
- chunk_strategy_version：`law_structured_v1`
- 评测对象：真实 `/api/v1/chat/sessions/{session_id}/messages` 会话链路
- 口径说明：本报告验证系统端到端阶段识别、争议点输出、赔偿测算前提和引用命中，不等同于离线四组检索对比实验。
- 数据集名称：`劳动争议论文语料评测数据集 v2`
- 数据集 schema：`paper_dataset_v2`
- 数据集口径：collection=`mixed_template_and_manual_curated` / annotation=`document_level_with_partial_exact_chunk_labels` / source=`open_law_corpus+manual_queries`
- 标注责任：labeler=`lmd16` / reviewer=`sample20_citation_audited_v1`
- 运行模式：`ML 增强` / embedding(config)=`siliconflow` / rerank(config)=`siliconflow`
- embedding 实际生效：`siliconflow` / `BAAI/bge-large-zh-v1.5` / fallback=`False`
- rerank 实际生效：`siliconflow` / `BAAI/bge-reranker-v2-m3` / fallback=`False`

## 指标总览
- workflow stage accuracy：0.5556
- issue extraction accuracy：0.6239
- compensation eligibility accuracy：0.6239
- citation hit rate：0.5983
- citation top1 hit rate：0.3077
- citation reference rate：0.6667
- citation precision@3：0.2735
- exact chunk hit@3：0.7069
- empty recall rate：0.3333
- avg retrieval ms：932.60
- avg generation ms：18857.39
- avg total ms：19808.75

## 使用说明
- 本报告用于答辩和论文里的系统级证据，不应和规则模块评测混写。
- `citation hit rate` 只说明至少命中相关文档，不等于引用精准，因此应同时看 `citation precision@3`。

## 人工抽检建议样本
- paper_labor_021：自动指标失败样本 / stage=compensation_estimate / citation_precision@3=0.0 / query=加班费怎么测算
- paper_labor_022：自动指标失败样本 / stage=compensation_estimate / citation_precision@3=0.0 / query=请问加班费怎么测算
- paper_labor_023：自动指标失败样本 / stage=compensation_estimate / citation_precision@3=0.0 / query=我想确认一下，加班费怎么测算
- paper_labor_024：自动指标失败样本 / stage=compensation_estimate / citation_precision@3=0.0 / query=如果按我的情况，加班费怎么测算
- paper_labor_025：自动指标失败样本 / stage=compensation_estimate / citation_precision@3=0.0 / query=麻烦结合劳动法规说明：加班费怎么测算
- paper_labor_051：自动指标失败样本 / stage=action_plan / citation_precision@3=0.6667 / query=劳动仲裁应该向哪里的仲裁委员会申请
- paper_labor_052：自动指标失败样本 / stage=action_plan / citation_precision@3=0.6667 / query=请问劳动仲裁应该向哪里的仲裁委员会申请
- paper_labor_053：自动指标失败样本 / stage=action_plan / citation_precision@3=0.6667 / query=我想确认一下，劳动仲裁应该向哪里的仲裁委员会申请
- paper_labor_054：自动指标失败样本 / stage=action_plan / citation_precision@3=0.6667 / query=如果按我的情况，劳动仲裁应该向哪里的仲裁委员会申请
- paper_labor_055：自动指标失败样本 / stage=action_plan / citation_precision@3=0.6667 / query=麻烦结合劳动法规说明：劳动仲裁应该向哪里的仲裁委员会申请
- paper_labor_056：自动指标失败样本 / stage=intake / citation_precision@3=0.6667 / query=女职工产假和生育保护有哪些基本规定
- paper_labor_057：自动指标失败样本 / stage=intake / citation_precision@3=0.6667 / query=请问女职工产假和生育保护有哪些基本规定
- paper_labor_058：自动指标失败样本 / stage=intake / citation_precision@3=0.3333 / query=我想确认一下，女职工产假和生育保护有哪些基本规定
- paper_labor_059：自动指标失败样本 / stage=intake / citation_precision@3=0.6667 / query=如果按我的情况，女职工产假和生育保护有哪些基本规定
- paper_labor_060：自动指标失败样本 / stage=intake / citation_precision@3=0.6667 / query=麻烦结合劳动法规说明：女职工产假和生育保护有哪些基本规定
- paper_labor_066：自动指标失败样本 / stage=intake / citation_precision@3=0.6667 / query=女职工在夜班和高强度劳动方面有哪些限制
- paper_labor_067：自动指标失败样本 / stage=intake / citation_precision@3=0.3333 / query=请问女职工在夜班和高强度劳动方面有哪些限制
- paper_labor_068：自动指标失败样本 / stage=intake / citation_precision@3=0.6667 / query=我想确认一下，女职工在夜班和高强度劳动方面有哪些限制
- paper_labor_069：自动指标失败样本 / stage=intake / citation_precision@3=0.3333 / query=如果按我的情况，女职工在夜班和高强度劳动方面有哪些限制
- paper_labor_070：自动指标失败样本 / stage=intake / citation_precision@3=0.6667 / query=麻烦结合劳动法规说明：女职工在夜班和高强度劳动方面有哪些限制

## 失败样例
- paper_labor_021：stage=compensation_estimate (expected compensation_estimate), issues=['加班费争议'] (expected ['加班费争议']), citation_hit=False, citation_precision@3=0.0, cited=['doc_82e757376b43', 'doc_82e757376b43', 'doc_82e757376b43'], relevant=['doc_7ce61d92eddc']
- paper_labor_022：stage=compensation_estimate (expected compensation_estimate), issues=['加班费争议'] (expected ['加班费争议']), citation_hit=False, citation_precision@3=0.0, cited=['doc_82e757376b43', 'doc_82e757376b43', 'doc_82e757376b43'], relevant=['doc_7ce61d92eddc']
- paper_labor_023：stage=compensation_estimate (expected compensation_estimate), issues=['加班费争议'] (expected ['加班费争议']), citation_hit=False, citation_precision@3=0.0, cited=['doc_82e757376b43', 'doc_82e757376b43', 'doc_e514d301a431'], relevant=['doc_7ce61d92eddc']
- paper_labor_024：stage=compensation_estimate (expected compensation_estimate), issues=['加班费争议'] (expected ['加班费争议']), citation_hit=False, citation_precision@3=0.0, cited=['doc_82e757376b43', 'doc_82e757376b43', 'doc_e514d301a431'], relevant=['doc_7ce61d92eddc']
- paper_labor_025：stage=compensation_estimate (expected compensation_estimate), issues=['加班费争议'] (expected ['加班费争议']), citation_hit=False, citation_precision@3=0.0, cited=['doc_82e757376b43', 'doc_82e757376b43', 'doc_e514d301a431'], relevant=['doc_7ce61d92eddc']
- paper_labor_026：stage=evidence_checklist (expected evidence_checklist), issues=['加班费争议'] (expected ['加班费争议']), citation_hit=False, citation_precision@3=0.0, cited=['doc_82e757376b43', 'doc_e514d301a431', 'doc_82e757376b43'], relevant=['doc_7ce61d92eddc']
- paper_labor_029：stage=evidence_checklist (expected evidence_checklist), issues=['加班费争议'] (expected ['加班费争议']), citation_hit=False, citation_precision@3=0.0, cited=['doc_e514d301a431', 'doc_82e757376b43', 'doc_82e757376b43'], relevant=['doc_7ce61d92eddc']
- paper_labor_030：stage=evidence_checklist (expected evidence_checklist), issues=['加班费争议'] (expected ['加班费争议']), citation_hit=False, citation_precision@3=0.0, cited=['doc_82e757376b43', 'doc_e514d301a431', 'doc_82e757376b43'], relevant=['doc_7ce61d92eddc']
- paper_labor_051：stage=action_plan (expected action_plan), issues=['解除/辞退补偿'] (expected []), citation_hit=True, citation_precision@3=0.6667, cited=['doc_e514d301a431', 'doc_e514d301a431', 'doc_81d7b40e0140'], relevant=['doc_e514d301a431']
- paper_labor_052：stage=action_plan (expected action_plan), issues=['解除/辞退补偿'] (expected []), citation_hit=True, citation_precision@3=0.6667, cited=['doc_e514d301a431', 'doc_e514d301a431', 'doc_81d7b40e0140'], relevant=['doc_e514d301a431']
- paper_labor_053：stage=action_plan (expected action_plan), issues=['解除/辞退补偿'] (expected []), citation_hit=True, citation_precision@3=0.6667, cited=['doc_e514d301a431', 'doc_e514d301a431', 'doc_81d7b40e0140'], relevant=['doc_e514d301a431']
- paper_labor_054：stage=action_plan (expected action_plan), issues=['解除/辞退补偿'] (expected []), citation_hit=True, citation_precision@3=0.6667, cited=['doc_e514d301a431', 'doc_e514d301a431', 'doc_81d7b40e0140'], relevant=['doc_e514d301a431']
