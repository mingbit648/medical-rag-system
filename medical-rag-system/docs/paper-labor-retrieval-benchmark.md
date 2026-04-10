# 劳动争议四组检索对比实验报告

- schema_version：`retrieval_benchmark_v2`
- 知识库：`劳动争议论文语料库` / `kb_b7f8dff8fb58`
- 样本数：117
- 重复次数：3
- dataset_version：`d4d338ffbe7a3ada`
- corpus_version：`1cdd9b0136a24c77`
- chunk_strategy_version：`law_structured_v1`
- 运行归档：`run_649b0d2a9650`, `run_ad0bfa609b8a`, `run_649072765b27`
- 数据集名称：`劳动争议论文语料评测数据集 v2`
- 数据集 schema：`paper_dataset_v2`
- 数据集口径：collection=`mixed_template_and_manual_curated` / annotation=`document_level_with_partial_exact_chunk_labels` / source=`open_law_corpus+manual_queries`
- 标注责任：labeler=`lmd16` / reviewer=`sample20_citation_audited_v1`
- 数据集说明：劳动争议论文语料评测数据集，覆盖劳动合同、劳动法、仲裁、监察、女职工保护和就业服务规定，并用于 full scope 语料下的干扰项检索评测。
- 运行模式：`ML 增强` / embedding=`siliconflow` / rerank=`siliconflow`
- embedding 实际生效：`siliconflow` / `BAAI/bge-large-zh-v1.5` / fallback=`False`
- rerank 实际生效：`siliconflow` / `BAAI/bge-reranker-v2-m3` / fallback=`False`

## 组间均值对比
| Group | Recall@5 mean±std | Hit@5 mean±std | Top1 mean±std | MRR mean±std | ExactChunk@5 |
|---|---:|---:|---:|---:|---:|
| bm25_only | 0.5385 ± 0.0000 | 0.7521 ± 0.0000 | 0.4017 ± 0.0000 | 0.5271 ± 0.0000 | 0.7349 ± 0.0000 |
| vector_only | 0.7265 ± 0.0000 | 0.8974 ± 0.0000 | 0.6410 ± 0.0000 | 0.7434 ± 0.0000 | 0.9398 ± 0.0000 |
| hybrid_no_rerank | 0.6567 ± 0.0000 | 0.8462 ± 0.0000 | 0.5897 ± 0.0000 | 0.6946 ± 0.0000 | 0.8554 ± 0.0000 |
| hybrid_rerank | 0.7080 ± 0.0000 | 0.8803 ± 0.0000 | 0.5385 ± 0.0000 | 0.6753 ± 0.0003 | 0.9157 ± 0.0000 |

## 结论口径
- 当前重复实验下 Recall@5 均值最高的组别：`vector_only`
- 论文或答辩应优先引用均值和失败样例，不应只引用单次最好结果。
- 若 `bm25_only` 仍优于混合链路，应如实说明复杂链路尚未稳定超过强关键词基线。
