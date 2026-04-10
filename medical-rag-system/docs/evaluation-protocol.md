# 评测口径说明

本仓库当前把毕业设计相关评测拆成三类，并额外区分 `demo profile` 与 `paper profile`，避免把不同语料、不同目标和不同指标混写到同一张表里。

## 1. 规则模块评测

- 报告文件：`docs/labor-rule-module-benchmark.md`
- 脚本：`python scripts/run_labor_rule_module_benchmark.py`
- 评测对象：`build_labor_workflow_payload(...)`
- 适用结论：工作流阶段识别、争议点提取、赔偿测算前提判断
- 不适用结论：整套聊天系统端到端效果

## 2. 系统端到端评测

- 报告文件：`docs/labor-system-evaluation.md`
- 脚本：`python scripts/run_labor_system_evaluation.py`
- 评测对象：真实 `/api/v1/chat/sessions/{session_id}/messages` 会话链路
- 核心指标：
  - `workflow stage accuracy`
  - `issue extraction accuracy`
  - `compensation eligibility accuracy`
  - `citation hit rate`
  - `citation precision@3`
- 附加指标：
  - `citation top1 hit rate`
  - `exact chunk hit@3`（仅对标注了 `relevant_chunk_ids` 的样本生效）
  - `empty recall rate`
  - 检索 / 生成耗时
  - `manual_review_queue` 人工抽检建议样本

## 3. 四组检索对比实验

- 报告文件：`docs/labor-retrieval-benchmark.md`
- 脚本：`python scripts/run_experiment.py --repeat 3`
- 评测对象：`bm25_only / vector_only / hybrid_no_rerank / hybrid_rerank`
- 核心指标：
  - `Recall@5`
  - `Hit@5`
  - `Top1 hit`
  - `MRR`
  - `ExactChunk@5`（仅对 chunk 级标注样本生效）
- 引用要求：
  - 至少报告均值，不只引用单次结果
  - 同时保留每次运行的 `run.json / report.md / cases.csv`
  - 若 3 次重复的标准差全为 `0`，必须说明该配置下 pipeline 基本是确定性的，这不等于统计稳健性
  - 若 `bm25_only` 仍优于混合链路，必须如实说明复杂链路尚未稳定超过强关键词基线

## 4. 数据集分层

### 4.1 demo profile

- 数据集：`scripts/labor_special_dataset.json`
- 规模：`30` 条受控样本
- 适用范围：答辩演示、规则模块稳定性验证、最小系统闭环验收
- 不适用范围：直接代表真实法律文本复杂度或论文泛化结论

### 4.2 paper profile

- 数据集：`scripts/labor_paper_dataset.json`
- 规模：`117` 条样本
- 生成脚本：`python scripts/build_labor_paper_dataset.py`
- 适用范围：论文语料、干扰项检索、扩展问题覆盖
- 特点：
  - 覆盖劳动合同法、劳动法、劳动争议调解仲裁法、劳动保障监察条例、女职工劳动保护特别规定、劳动就业服务企业管理规定
  - 当前由 `95` 条模板扩展样本 + `22` 条手工独立问句组成
  - 设计为在 `paper --paper-scope full` 语料下与非劳动法规共同评测，模拟干扰项场景
  - 数据集头部额外记录 `collection_method / annotation_level / labeler / reviewer / source_type`

## 5. 数据集字段

当前评测样本统一使用以下字段：

- `query`：用户问题
- `profile`：会话预置案情，系统评测前会写入 `case_profile`
- `relevant_doc_ids`：相关文档别名，供检索实验和引用命中判断使用
- `relevant_chunk_ids`：若已标注到切片，可直接用于 `ExactChunk` 指标
- `expected_workflow_stage`：期望工作流阶段
- `expected_issue_codes`：期望争议点代码
- `expected_can_estimate_compensation`：是否具备测算前提
- `notes`：样本来源、分组或人工标注说明

## 6. JSON Schema 约束

所有正式评测 JSON 至少应记录以下字段：

- `schema_version`
- `dataset_version`
- `corpus_version`（若该评测依赖知识库语料）
- `chunk_strategy_version`（若该评测依赖切分策略）
- `runtime_profile`
- `embedding_runtime`
- `rerank_runtime`
- `dataset_metadata`

规则模块评测不依赖外部检索链路，因此 `corpus_version / chunk_strategy_version / embedding_runtime / rerank_runtime` 可显式记录为 `null` 或离线说明。

## 7. 推荐执行命令

受控演示评测：

```powershell
python scripts/run_labor_rule_module_benchmark.py
python scripts/run_labor_system_evaluation.py
python scripts/run_experiment.py --repeat 3
```

论文语料评测：

```powershell
python scripts/build_labor_paper_dataset.py
python scripts/run_paper_system_evaluation.py
python scripts/run_paper_retrieval_benchmark.py --repeat 3
python scripts/build_citation_audit_sheet.py
```

推荐同时确认：

- `GET /health` 显示 `runtime_profile=ML 增强`
- `runtime_profile.configured_llm_provider / configured_llm_model` 与当前论文运行口径一致
- `embedding_runtime / rerank_runtime` 的 `effective_provider` 均为 `siliconflow`
- 若发生 fallback，则不能继续沿用 “SiliconFlow 全量” 口径描述论文主结果

## 8. 论文与答辩引用建议

- 规则模块结论引用规则模块报告
- 端到端系统结论引用系统评测报告
- 检索优劣结论引用四组检索对比实验
- `demo profile` 结论只用于证明系统闭环
- `paper profile` 结论才适合用于说明扩展语料下的检索表现
- `paper profile` 结论若仍来自旧版 `95` 条数据集或抽样 `12/95` 报告，必须显式标注为“历史快照”，不能充当最终论文主结果
- 不再直接引用旧的 `experiment_results.json`
