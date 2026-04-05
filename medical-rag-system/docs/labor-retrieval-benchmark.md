# 劳动争议四组检索对比实验报告

- 知识库：`劳动争议演示库-v2` / `kb_b811e235a3f2`
- 重复次数：3
- dataset_version：`4753a2a90eccb295`
- corpus_version：`9479f36abf607f75`
- chunk_strategy_version：`law_structured_v1`
- 运行归档：`run_6d5663db23b4`, `run_19a4b599c2cf`, `run_b046eb79ab0c`
- 运行模式：`演示优先` / embedding=`hash` / rerank=`heuristic`

## 组间均值对比
| Group | Recall@5 mean±std | Hit@5 mean±std | MRR mean±std |
|---|---:|---:|---:|
| bm25_only | 0.7833 ± 0.0000 | 0.9667 ± 0.0000 | 0.6239 ± 0.0000 |
| vector_only | 0.8444 ± 0.0000 | 1.0000 ± 0.0000 | 0.7317 ± 0.0000 |
| hybrid_no_rerank | 0.8000 ± 0.0000 | 0.9667 ± 0.0000 | 0.7706 ± 0.0000 |
| hybrid_rerank | 0.8389 ± 0.0000 | 0.9333 ± 0.0000 | 0.6622 ± 0.0000 |

## 结论口径
- 当前重复实验下 Recall@5 均值最高的组别：`vector_only`
- 论文或答辩应优先引用均值和失败样例，不应只引用单次最好结果。
- 若 `bm25_only` 仍优于混合链路，应如实说明复杂链路尚未稳定超过强关键词基线。
