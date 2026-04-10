# 语料 Profile 说明

毕业设计当前区分两套语料，分别服务于答辩演示和论文实验。

## 1. demo profile

- 默认知识库名：`劳动争议演示库-v2`
- 导入命令：`python scripts/seed_documents.py --profile demo`
- 数据集：`scripts/labor_special_dataset.json`
- 评测命令：
  - `python scripts/run_labor_system_evaluation.py`
  - `python scripts/run_experiment.py --repeat 3`
- 来源目录：`docs/labor-demo-kb`
- 特点：
  - 文档短、类别受控
  - 用于演示 workflow、引用回溯、案件工作台、纪要导出
  - 不适合直接代表真实法律文本复杂度

## 2. paper profile

- 默认知识库名：`劳动争议论文语料库`
- 导入命令：
  - `python scripts/seed_documents.py --profile paper --paper-scope labor`
  - `python scripts/seed_documents.py --profile paper --paper-scope full`
- 数据集：
  - 生成命令：`python scripts/build_labor_paper_dataset.py`
  - 输出文件：`scripts/labor_paper_dataset.json`
  - 当前版本：`paper_dataset_v2`
- 评测命令：
  - `python scripts/run_paper_system_evaluation.py`
  - `python scripts/run_paper_retrieval_benchmark.py --repeat 3`
- 默认来源目录按以下顺序解析：
  - `--docs-dir`
  - 环境变量 `LEGAL_RAG_PAPER_DOCS_DIR`
  - 仓库外层 `国家法律法规数据`
  - `../medical-rag-materials-archive/国家法律法规数据`
- `labor`：只导入劳动领域法规
- `full`：同时导入劳动与非劳动法规，构造更接近论文实验的干扰项场景
- `paper profile` 数据集当前由 `95` 条模板扩展样本 + `22` 条手工独立问句组成
- 数据集头部会显式记录 `collection_method / annotation_level / labeler / reviewer / source_type`
- 当前仓库已验证可见的劳动领域基础文件包括：
  - `中华人民共和国劳动法`
  - `中华人民共和国劳动合同法`
  - `中华人民共和国劳动争议调解仲裁法`
  - `劳动保障监察条例`
  - `女职工劳动保护特别规定`
  - `劳动就业服务企业管理规定`

## 3. 当前建议

- 答辩演示：优先使用 `demo`
- 论文实验：优先使用 `paper`
- 论文终版：优先使用 `paper_dataset_v2 + SiliconFlow 全量` 重新留档
- 需要补 chunk 标注时，可执行 `python scripts/generate_label_candidates.py --kb-profile paper`
- 需要补 citation 人工抽检表时，可执行 `python scripts/build_citation_audit_sheet.py`
- 如果需要可追溯报告，实验报告中必须同时记录：
  - `schema_version`
  - `dataset_version`
  - `corpus_version`
  - `chunk_strategy_version`
  - `runtime_profile`
  - 实际 `embedding / rerank / fallback`
- 资料归档目录中的原始法规可作为本地复跑输入，但资料目录本身不属于需要推送的仓库内容

## 4. 不建议混说的口径

- 不要把 `demo profile` 的高命中结果直接表述成“真实复杂语料下的普遍效果”
- 不要把 `paper profile` 的 full scope 检索结果与 `demo profile` 的闭环验收混到同一张结论表
- 如果 `paper profile` 尚未重跑，就只能引用 `demo profile` 结论，并明确它是受控演示语料
