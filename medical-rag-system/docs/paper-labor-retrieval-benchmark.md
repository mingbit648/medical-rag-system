# 劳动争议四组检索对比实验报告

- schema_version：`retrieval_benchmark_v2`
- 知识库：`默认知识库` / `kb_077e2c08aad1`
- 重复次数：1
- dataset_version：`2e3aca393fb9cb70`
- corpus_version：`5ac8363f8d59ae83`
- chunk_strategy_version：`law_structured_v1`
- 运行归档：`run_3612c79dc44b`
- 运行模式：`演示优先` / embedding=`hash` / rerank=`heuristic`

## 组间均值对比
| Group | Recall@5 mean±std | Hit@5 mean±std | Top1 mean±std | MRR mean±std | ExactChunk@5 |
|---|---:|---:|---:|---:|---:|
| bm25_only | 0.7632 ± 0.0000 | 0.8632 ± 0.0000 | 0.5053 ± 0.0000 | 0.6365 ± 0.0000 | n/a (0 cases) |
| vector_only | 0.5579 ± 0.0000 | 0.6737 ± 0.0000 | 0.3263 ± 0.0000 | 0.4540 ± 0.0000 | n/a (0 cases) |
| hybrid_no_rerank | 0.6842 ± 0.0000 | 0.8211 ± 0.0000 | 0.4737 ± 0.0000 | 0.6179 ± 0.0000 | n/a (0 cases) |
| hybrid_rerank | 0.6684 ± 0.0000 | 0.8000 ± 0.0000 | 0.5789 ± 0.0000 | 0.6644 ± 0.0000 | n/a (0 cases) |

## 结论口径
- 当前重复实验下 Recall@5 均值最高的组别：`bm25_only`
- 论文或答辩应优先引用均值和失败样例，不应只引用单次最好结果。
- 若 `bm25_only` 仍优于混合链路，应如实说明复杂链路尚未稳定超过强关键词基线。

## 重复说明
- 当前重复运行的标准差为 0，说明该配置下 pipeline 基本是确定性的。
- 这只能说明“同配置重复一致”，不等于统计意义上的稳健泛化；论文和答辩应明确说明这一点。
