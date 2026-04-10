# 劳动争议四组检索对比实验报告

- schema_version：`retrieval_benchmark_v2`
- 知识库：`劳动争议演示库-v2` / `kb_6744acf73008`
- 样本数：30
- 重复次数：3
- dataset_version：`4753a2a90eccb295`
- corpus_version：`9479f36abf607f75`
- chunk_strategy_version：`law_structured_v1`
- 运行归档：`run_c2bbf105c550`, `run_dbc045fec667`, `run_fa717ec8afcd`
- 数据集名称：`劳动争议演示评测数据集 v2`
- 数据集 schema：`labor_demo_dataset_v2`
- 数据集口径：collection=`manual_curated_demo` / annotation=`document_level_with_partial_chunk_candidates` / source=`demo_kb+manual_queries`
- 标注责任：labeler=`lmd16` / reviewer=`self_reviewed_demo_v1`
- 数据集说明：劳动争议专项评测数据集，覆盖法条检索、赔偿测算、证据清单、仲裁流程、文书模板与纪要场景。
- 运行模式：`演示优先` / embedding=`hash` / rerank=`heuristic`
- embedding 实际生效：`hash` / `hash-256` / fallback=`False`
- rerank 实际生效：`heuristic` / `heuristic` / fallback=`False`

## 组间均值对比
| Group | Recall@5 mean±std | Hit@5 mean±std | Top1 mean±std | MRR mean±std | ExactChunk@5 |
|---|---:|---:|---:|---:|---:|
| bm25_only | 0.7833 ± 0.0000 | 0.9667 ± 0.0000 | 0.4333 ± 0.0000 | 0.6239 ± 0.0000 | n/a (0 cases) |
| vector_only | 0.8444 ± 0.0000 | 1.0000 ± 0.0000 | 0.5667 ± 0.0000 | 0.7317 ± 0.0000 | n/a (0 cases) |
| hybrid_no_rerank | 0.8000 ± 0.0000 | 0.9667 ± 0.0000 | 0.6333 ± 0.0000 | 0.7706 ± 0.0000 | n/a (0 cases) |
| hybrid_rerank | 0.8389 ± 0.0000 | 0.9333 ± 0.0000 | 0.4667 ± 0.0000 | 0.6622 ± 0.0000 | n/a (0 cases) |

## 结论口径
- 当前重复实验下 Recall@5 均值最高的组别：`vector_only`
- 论文或答辩应优先引用均值和失败样例，不应只引用单次最好结果。
- 若 `bm25_only` 仍优于混合链路，应如实说明复杂链路尚未稳定超过强关键词基线。

## 重复说明
- 当前重复运行的标准差为 0，说明该配置下 pipeline 基本是确定性的。
- 这只能说明“同配置重复一致”，不等于统计意义上的稳健泛化；论文和答辩应明确说明这一点。
