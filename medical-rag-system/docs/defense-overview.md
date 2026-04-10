# 答辩速览

## 1. 系统目标

本项目面向中国劳动争议场景，构建一个“法律辅助咨询 RAG 系统”，用于把知识库检索、引用回溯、争议 workflow、咨询纪要导出与专项评测串成可演示、可复现的完整闭环。

> 本系统仅提供法律信息辅助，不构成正式法律意见。

## 2. 技术路线

- 后端：FastAPI + PostgreSQL
- 检索：BM25 + 向量召回 + RRF 融合 + rerank
- 前端：Next.js 14 + TypeScript + Tailwind + Radix/shadcn
- 工作流：基于 `case_profile` 与聊天上下文生成劳动争议 workflow 元数据

## 3. 架构总览

```mermaid
flowchart LR
    A["Browser"] --> B["Next.js 14 / Nginx"]
    B --> C["FastAPI API"]
    C --> D["PostgreSQL"]
    C --> E["BM25"]
    C --> F["Memory / Optional Chroma"]
    C --> G["LLM / Embedding / Rerank Provider"]
    C --> H["Workflow & Session Service"]
    H --> D
```

## 4. 运行模式说明

- 演示模式：
  - 目标是保证 Docker 默认闭环、验收脚本和答辩演示稳定。
  - 默认使用 memory 向量后端 + hash embedding + heuristic rerank。
  - 适合展示系统能力，不适合直接拿来当“最优算法效果”结论。
- ML 增强模式：
  - 目标是论文/答辩中的算法效果对比。
  - 需要显式打开 ML 依赖，并记录实际 `embedding_provider / embedding_model / rerank_provider / rerank_model / fallback`。
  - 运行后要配合专项 benchmark 或实验归档报告一起展示。

更完整的表述见 `docs/defense-runtime-modes.md`。

## 5. 模块划分

- 知识库管理：文档导入、分类、建索引
- 检索问答：聊天、流式输出、引用回溯
- 劳动争议 workflow：阶段栏、争议识别、测算、证据、路径、纪要
- 工程验证：单测、构建、一键检查、专项评测、浏览器级闭环验收

## 6. 创新点

- 将通用 RAG 问答收口为“劳动争议办案工作流”，不是只做自由问答
- 引入 `workflow_stage / identified_issues / can_estimate_compensation` 等结构化输出
- 检索排序结合 workflow 阶段与知识库分类加权
- 咨询纪要可复制、可导出，形成演示闭环

## 7. 答辩时必须说明的取舍

- 当前聊天主链已采用 LangChain Runnable 编排，但混合检索、重排序、引用溯源和劳动争议 workflow 仍保持自研实现。
- 默认运行模式优先演示稳定，而不是直接追求最重的 ML 配置。
- `legal-shell` 现在只是兼容入口说明页，正式演示只走 `/login -> /chat -> /knowledge`。
- 规则模块评测、系统端到端评测、四组检索对比实验已经拆成三类报告，引用时必须说明用途差异。
- `demo profile` 只能证明“受控语料下的闭环能力”；若要讨论更接近论文口径的结论，应补充 `paper profile` 评测结果。
- `paper profile` 当前已经升级为 `117` 条样本（`95` 模板扩展 + `22` 手工独立问句）；若报告仍对应旧版数据集，只能按历史快照表述。

## 8. 已知边界

- 当前只覆盖中国劳动争议，不扩展到其他法律门类
- 规则测算属于演示版规则，不等同正式法律结论
- 浏览器级自动化当前只保留最小闭环验收，不是完整 UI 回归平台
- 若重复实验标准差为 `0`，只能说明当前配置下 pipeline 是确定性的，不等于统计稳健性

## 9. 演示步骤

1. 用 Docker 启动系统
2. 导入或选择劳动争议演示知识库
3. 进入聊天工作台，演示 5 条固定场景
4. 展示 workflow 面板、案情档案、引用材料、咨询纪要导出
5. 展示专项 benchmark 报告和一键检查脚本

## 10. 答辩时建议展示的材料

- `docs/defense-runtime-modes.md`
- `docs/submission-checklist.md`
- `docs/labor-demo-acceptance-report.md`
- `docs/labor-demo-kb/README.md`
- `docs/labor-rule-module-benchmark.md`
- `docs/labor-system-evaluation.md`
- `docs/labor-retrieval-benchmark.md`
- `docs/citation-audit-sheet.md`
- `scripts/generate_label_candidates.py`
- `scripts/check_all.py`
- `docs/implementation-gap.md`
- `../medical-rag-materials-archive/RIPER-5审查与整改报告.md`

## 11. 局限性与下一步

- 继续扩充 `paper profile` 数据集，并在 full scope 语料上跑独立报告
- 继续提高 chunk 级标注比例，使 `ExactChunk` 指标更有解释力
- 若时间允许，再补 1 条可重复执行的浏览器级 smoke test 脚本
