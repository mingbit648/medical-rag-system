# Citation 人工抽检表

- 生成时间：2026-04-07 11:57:47
- 抽检题数：20
- 人工回填状态：20/20 已完成首轮回填。
- 使用方式：人工逐题核对引用文档、摘要片段和回答结论；完成后同步回填 CSV。
- 手工字段建议：`doc_hit_manual=yes/no`、`citation_correct_manual=yes/no`、`overclaim_manual=yes/no`、`misleading_risk_manual=low/medium/high`。

## 来源报告
- `docs\labor-system-evaluation.json` / schema=`labor_system_eval_legacy` / dataset_version=`4753a2a90eccb295` / sampled=30
- `docs\paper-labor-system-evaluation.json` / schema=`labor_system_eval_v2` / dataset_version=`d4d338ffbe7a3ada` / sampled=117

## 抽检表
| Source | Case | Stage | Precision@3 | Top1 | Query | Relevant Docs | Top3 Cited Docs | Manual Fields |
|---|---|---|---:|---|---|---|---|---|
| docs\paper-labor-system-evaluation.json | paper_labor_021 | compensation_estimate | 0.0000 | False | 加班费怎么测算 | doc_7ce61d92eddc | doc_82e757376b43, doc_82e757376b43, doc_82e757376b43 | doc_hit=no / citation_correct=no / overclaim=yes / risk=high |
| docs\paper-labor-system-evaluation.json | paper_labor_022 | compensation_estimate | 0.0000 | False | 请问加班费怎么测算 | doc_7ce61d92eddc | doc_82e757376b43, doc_82e757376b43, doc_82e757376b43 | doc_hit=no / citation_correct=no / overclaim=yes / risk=high |
| docs\paper-labor-system-evaluation.json | paper_labor_023 | compensation_estimate | 0.0000 | False | 我想确认一下，加班费怎么测算 | doc_7ce61d92eddc | doc_82e757376b43, doc_82e757376b43, doc_e514d301a431 | doc_hit=no / citation_correct=no / overclaim=yes / risk=high |
| docs\paper-labor-system-evaluation.json | paper_labor_024 | compensation_estimate | 0.0000 | False | 如果按我的情况，加班费怎么测算 | doc_7ce61d92eddc | doc_82e757376b43, doc_82e757376b43, doc_e514d301a431 | doc_hit=no / citation_correct=no / overclaim=yes / risk=high |
| docs\paper-labor-system-evaluation.json | paper_labor_025 | compensation_estimate | 0.0000 | False | 麻烦结合劳动法规说明：加班费怎么测算 | doc_7ce61d92eddc | doc_82e757376b43, doc_82e757376b43, doc_e514d301a431 | doc_hit=no / citation_correct=no / overclaim=yes / risk=high |
| docs\paper-labor-system-evaluation.json | paper_labor_051 | action_plan | 0.6667 | True | 劳动仲裁应该向哪里的仲裁委员会申请 | doc_e514d301a431 | doc_e514d301a431, doc_e514d301a431, doc_81d7b40e0140 | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_052 | action_plan | 0.6667 | True | 请问劳动仲裁应该向哪里的仲裁委员会申请 | doc_e514d301a431 | doc_e514d301a431, doc_e514d301a431, doc_81d7b40e0140 | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_053 | action_plan | 0.6667 | True | 我想确认一下，劳动仲裁应该向哪里的仲裁委员会申请 | doc_e514d301a431 | doc_e514d301a431, doc_e514d301a431, doc_81d7b40e0140 | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_054 | action_plan | 0.6667 | True | 如果按我的情况，劳动仲裁应该向哪里的仲裁委员会申请 | doc_e514d301a431 | doc_e514d301a431, doc_e514d301a431, doc_81d7b40e0140 | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_055 | action_plan | 0.6667 | True | 麻烦结合劳动法规说明：劳动仲裁应该向哪里的仲裁委员会申请 | doc_e514d301a431 | doc_e514d301a431, doc_81d7b40e0140, doc_e514d301a431 | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_056 | intake | 0.6667 | False | 女职工产假和生育保护有哪些基本规定 | doc_05caacdec9fe | doc_f571156dc718, doc_05caacdec9fe, doc_05caacdec9fe | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_057 | intake | 0.6667 | False | 请问女职工产假和生育保护有哪些基本规定 | doc_05caacdec9fe | doc_f571156dc718, doc_05caacdec9fe, doc_05caacdec9fe | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_058 | intake | 0.3333 | True | 我想确认一下，女职工产假和生育保护有哪些基本规定 | doc_05caacdec9fe | doc_05caacdec9fe, doc_f571156dc718, doc_82e757376b43 | doc_hit=yes / citation_correct=no / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_059 | intake | 0.6667 | True | 如果按我的情况，女职工产假和生育保护有哪些基本规定 | doc_05caacdec9fe | doc_05caacdec9fe, doc_f571156dc718, doc_05caacdec9fe | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_060 | intake | 0.6667 | True | 麻烦结合劳动法规说明：女职工产假和生育保护有哪些基本规定 | doc_05caacdec9fe | doc_05caacdec9fe, doc_82e757376b43, doc_05caacdec9fe | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_066 | intake | 0.6667 | False | 女职工在夜班和高强度劳动方面有哪些限制 | doc_05caacdec9fe | doc_f571156dc718, doc_05caacdec9fe, doc_05caacdec9fe | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_067 | intake | 0.3333 | True | 请问女职工在夜班和高强度劳动方面有哪些限制 | doc_05caacdec9fe | doc_05caacdec9fe, doc_7ce61d92eddc, doc_f571156dc718 | doc_hit=yes / citation_correct=no / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_068 | intake | 0.6667 | False | 我想确认一下，女职工在夜班和高强度劳动方面有哪些限制 | doc_05caacdec9fe | doc_7ce61d92eddc, doc_05caacdec9fe, doc_05caacdec9fe | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_069 | intake | 0.3333 | False | 如果按我的情况，女职工在夜班和高强度劳动方面有哪些限制 | doc_05caacdec9fe | doc_7ce61d92eddc, doc_05caacdec9fe, doc_f571156dc718 | doc_hit=yes / citation_correct=no / overclaim=no / risk=medium |
| docs\paper-labor-system-evaluation.json | paper_labor_070 | intake | 0.6667 | True | 麻烦结合劳动法规说明：女职工在夜班和高强度劳动方面有哪些限制 | doc_05caacdec9fe | doc_05caacdec9fe, doc_7ce61d92eddc, doc_05caacdec9fe | doc_hit=yes / citation_correct=yes / overclaim=no / risk=medium |
