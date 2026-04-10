# 实验结果报告
**实验 ID**: `run_c2bbf105c550`
**模式**: `four_group_retrieval_benchmark`
**运行时间**: `2026-04-07T03:17:28.778672+00:00`

## 版本信息
- schema_version: `retrieval_benchmark_v2`
- dataset_version: `4753a2a90eccb295`
- corpus_version: `9479f36abf607f75`
- chunk_strategy_version: `law_structured_v1`
- vector_backend: `memory`
- runtime_profile: `演示优先` / `demo`
- embedding(实际): `hash` / `hash-256`
- embedding(配置): `hash` / `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- embedding fallback: `False` / `none`
- rerank(实际): `heuristic` / `heuristic`
- rerank(配置): `heuristic` / `heuristic`
- rerank fallback: `False` / `none`

## 结论摘要
- 最佳 Recall@5 组别：`vector_only` = 0.8444
- 最佳 MRR 组别：`hybrid_no_rerank` = 0.7706
- hybrid_rerank 相比 vector_only：Recall@5 -0.0055，MRR -0.0695
- hybrid_rerank 相比 bm25_only：Recall@5 +0.0556，MRR +0.0383
- 说明：若 bm25_only 优于 hybrid_rerank，说明当前复杂链路未稳定超过强关键词基线，答辩时必须如实说明。

## 组间指标对比
| Group | Recall@5 | Hit@5 | Top1 | MRR | ExactChunk@5 |
|---|---:|---:|---:|---:|---:|
| bm25_only | 0.7833 | 0.9667 | 0.4333 | 0.6239 | n/a (0 cases) |
| vector_only | 0.8444 | 1.0 | 0.5667 | 0.7317 | n/a (0 cases) |
| hybrid_no_rerank | 0.8 | 0.9667 | 0.6333 | 0.7706 | n/a (0 cases) |
| hybrid_rerank | 0.8389 | 0.9333 | 0.4667 | 0.6622 | n/a (0 cases) |

## 兼容视图
- 以下 baseline / improved 仅为兼容旧版报告字段，不代表它们一定是本次最优/最差组合。
- baseline(vector_only): Recall@5=0.8444, MRR=0.7317
- improved(hybrid_rerank): Recall@5=0.8389, MRR=0.6622

## 样例明细
### labor_special_01 - 未签劳动合同可以主张什么权利？
- bm25_only: Recall@5=0.5, Hit@5=1.0, Top1=0.0, MRR=0.3333, first_hit_rank=3, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None

### labor_special_02 - 公司没给我签劳动合同，还把我辞退了，怎么维权？
- bm25_only: Recall@5=0.5, Hit@5=1.0, Top1=0.0, MRR=0.2, first_hit_rank=5, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.3333, first_hit_rank=3, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.3333, first_hit_rank=3, exact_chunk_hit@5=None

### labor_special_03 - 违法辞退的经济补偿规则是什么？
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None

### labor_special_04 - 拖欠工资可以同时申请仲裁吗？
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None

### labor_special_05 - 劳动仲裁的时效怎么计算？
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None

### labor_special_06 - 劳动仲裁申请书模板怎么写？
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None

### labor_special_07 - 我在2024年3月入职，2026年1月被裁员，月工资8000，赔偿怎么算？
- bm25_only: Recall@5=0.5, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=0.0, MRR=0.5, first_hit_rank=2, exact_chunk_hit@5=None

### labor_special_08 - 我在2024年3月入职，2026年1月被辞退，月工资12000，公司没签合同，双倍工资怎么算？
- bm25_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- vector_only: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_no_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
- hybrid_rerank: Recall@5=1.0, Hit@5=1.0, Top1=1.0, MRR=1.0, first_hit_rank=1, exact_chunk_hit@5=None
