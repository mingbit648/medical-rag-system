# 实验结果报告
**实验 ID**: `run_649b0d2a9650`
**模式**: `four_group_retrieval_benchmark`
**运行时间**: `2026-04-06T02:52:40.043382+00:00`

## 版本信息
- schema_version: `retrieval_benchmark_v2`
- dataset_version: `d4d338ffbe7a3ada`
- corpus_version: `1cdd9b0136a24c77`
- chunk_strategy_version: `law_structured_v1`
- vector_backend: `memory`
- runtime_profile: `ML 增强` / `ml`
- embedding(实际): `siliconflow` / `BAAI/bge-large-zh-v1.5`
- embedding(配置): `siliconflow` / `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- embedding fallback: `False` / `none`
- rerank(实际): `siliconflow` / `BAAI/bge-reranker-v2-m3`
- rerank(配置): `siliconflow` / `BAAI/bge-reranker-v2-m3`
- rerank fallback: `False` / `none`

## 结论摘要
- 最佳 Recall@5 组别：`vector_only` = 0.7265
- 最佳 MRR 组别：`vector_only` = 0.7434
- hybrid_rerank 相比 vector_only：Recall@5 -0.0185，MRR -0.0679
- hybrid_rerank 相比 bm25_only：Recall@5 +0.1695，MRR +0.1484
- 说明：若 bm25_only 优于 hybrid_rerank，说明当前复杂链路未稳定超过强关键词基线，答辩时必须如实说明。

## 组间指标对比
| Group | Recall@5 | Hit@5 | Top1 | MRR | ExactChunk@5 |
|---|---:|---:|---:|---:|---:|
| bm25_only | 0.5385 | 0.7521 | 0.4017 | 0.5271 | 0.7349 |
| vector_only | 0.7265 | 0.8974 | 0.641 | 0.7434 | 0.9398 |
| hybrid_no_rerank | 0.6567 | 0.8462 | 0.5897 | 0.6946 | 0.8554 |
| hybrid_rerank | 0.708 | 0.8803 | 0.5385 | 0.6755 | 0.9157 |

## 兼容视图
- 以下 baseline / improved 仅为兼容旧版报告字段，不代表它们一定是本次最优/最差组合。
- baseline(vector_only): Recall@5=0.7265, MRR=0.7434
- improved(hybrid_rerank): Recall@5=0.708, MRR=0.6755

## 样例明细
### paper_labor_001 - 未签劳动合同可以主张哪些权利
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.2, first_hit_rank=5, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None

### paper_labor_002 - 请问未签劳动合同可以主张哪些权利
- bm25_only: Recall@5=0.0, Hit@5=0.0, Top1=0.0, MRR=0.0, first_hit_rank=None, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.3333, first_hit_rank=3, exact_chunk_hit@5=None

### paper_labor_003 - 我想确认一下，未签劳动合同可以主张哪些权利
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.3333, first_hit_rank=3, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None

### paper_labor_004 - 如果按我的情况，未签劳动合同可以主张哪些权利
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None

### paper_labor_005 - 麻烦结合劳动法规说明：未签劳动合同可以主张哪些权利
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None

### paper_labor_006 - 公司没签劳动合同又把我辞退了，维权路径怎么走
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.25, first_hit_rank=4, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None

### paper_labor_007 - 请问公司没签劳动合同又把我辞退了，维权路径怎么走
- bm25_only: Recall@5=0.5, Hit@5=1.0, Top1=0.0, MRR=0.2, first_hit_rank=5, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None

### paper_labor_008 - 我想确认一下，公司没签劳动合同又把我辞退了，维权路径怎么走
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.3333, first_hit_rank=3, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
