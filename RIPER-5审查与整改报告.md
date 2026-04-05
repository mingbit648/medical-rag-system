# 当前仓库的 RIPER-5 审查与整改报告

## 0. 审查基线

- 审查范围：外层 `需求文档.md`、`技术方案.md`、`项目文档.md`，以及内层 `medical-rag-system` 的代码、测试、Docker、前端构建配置与现有 `docs/` 产物。
- 审查口径：以“毕设答辩可交付性”优先，不按生产系统标准拔高要求。
- 已确认的基线事实：
  - 整改前基线：后端单测 `61` 项通过，前端单测 `22` 项通过。
  - 后端入口 `python -c "import app.main; print('backend_import_ok')"` 可导入。
  - 前端生产构建可通过；此前出现的 `spawn EPERM` 属于沙箱限制，不是代码本身构建失败。
- 审查主线：
  - 项目是否形成“导入 -> 检索 -> 生成 -> 引用 -> workflow -> 评测”的演示闭环。
  - 论文/PRD/项目文档的叙事是否与当前仓库实现一致。

## 1. Research（研究分析）

### 1.1 PRD 功能点与当前实现映射

| 功能项 | 状态 | 仓库证据 | 结论 |
| --- | --- | --- | --- |
| FR-01 文档接入与解析 | 已落地 | `backend/app/core/doc_ingestion.py`、`backend/app/routers/docs.py` | 支持 PDF/HTML/DOCX/TXT 导入，保留原文件与元数据。 |
| FR-02 文本分块 | 已落地 | `backend/app/core/chunker.py` | 已从纯字符切块升级为按法条结构识别后的语义单元 + 滑窗切分。 |
| FR-03 双索引构建 | 已落地 | `backend/app/core/rag_engine_impl.py`、`backend/app/core/retriever.py` | BM25 + 向量召回均已实现，默认支持 memory，保留 Chroma 可选路径。 |
| FR-04 混合检索融合 | 已落地 | `backend/app/core/retriever.py` | 已实现 RRF 融合。 |
| FR-05 rerank | 已落地 | `backend/app/core/retriever.py` | 支持 SiliconFlow / CrossEncoder / heuristic fallback。 |
| FR-06 RAG 问答引擎 | 已落地 | `backend/app/core/generator.py`、`backend/app/core/rag_engine_retrieve.py` | 已支持回答生成、结构化工作流输出和无证据降级。 |
| FR-07 引用溯源 | 已落地 | `backend/app/core/generator.py`、`backend/app/routers/citations.py` | 引用可持久化、查看、打开原文。 |
| FR-08 FastAPI + 流式响应 | 已落地 | `backend/app/routers/chat.py` | 支持普通问答、SSE 流式问答、多轮会话。 |
| FR-09 前端对话界面 | 已落地 | `frontend/app/chat/chat-workspace.tsx` | 已有聊天工作台、workflow 面板、案情档案、引用抽屉。 |
| FR-10 对比实验 | 已落地但证据链需收口 | `backend/app/core/rag_engine_experiment.py`、`scripts/run_labor_special_benchmark.py` | 四组对比实验框架齐了，但报告与产物治理还需要更统一。 |
| FR-11 页码/定位增强 | 已落地基础版 | `chunker.py`、viewer 接口 | PDF/文本文档已保留定位信息，但严格版高亮仍受抽取质量影响。 |
| FR-12 检索过程可视化/解释 | 已落地基础版 | `backend/app/routers/retrieve.py` | 调试接口能返回 BM25/vector/fusion/rerank，但前端不是独立解释页。 |
| FR-16 引用查看高亮 | 已落地 | `backend/app/routers/citations.py`、`frontend/app/chat/chat-workspace.tsx` | 支持查看摘录、打开原文与 viewer 高亮。 |

### 1.2 真实架构

- 后端：FastAPI + PostgreSQL + 手写 repository。
- 检索：BM25 + 内存/可选 Chroma 向量召回 + RRF + rerank。
- 生成：OpenAI 兼容接口 / mock fallback，且现在会强制输出“结论 / 依据 / 风险提示 / 下一步建议”骨架。
- 前端：Next.js 14 静态导出 + Nginx 代理。
- 评测：一套是离线四组对比实验，一套是在线专项 benchmark；两者目标不同，不能混着吹。

### 1.3 当前约束与遗漏

- 外部依赖约束明显：LLM、embedding、rerank 都可能 fallback，必须在实验记录里写清楚。
- 路由级 / E2E 证据以前偏弱，本轮已补接口级测试，但浏览器级回归仍不是强项。
- schema 演进仍偏毕设式运行时补字段，适合演示，不适合长期维护。
- 在线评测报告以前没有稳定落 dataset/corpus/chunk/rerank 版本信息，本轮已把脚本补到位，旧报告需要重新生成才能完全刷新。

## 2. Innovate（创新评估）

### 2.1 当前方案已有亮点

- 不是只做自由问答，而是把劳动争议问答收口到 workflow：阶段、争议焦点、测算、证据、路径、纪要。
- 引用不止展示 snippet，还支持原文定位和高亮，答辩展示力很强。
- 检索链路不是单一向量检索，支持 BM25、RRF、rerank 和 fallback，可解释性比纯黑盒强。
- 会话层不是一次性聊天，已经补了案情档案、缺失字段提示和会话摘要。

### 2.2 可落地优化方案评分

| 方案 | 可行性 | 成本 | 风险 | 说明 |
| --- | ---: | ---: | ---: | --- |
| 法律结构化切分升级 | 5 | 3 | 2 | 已有法条级切分基础，继续细化到款/项/定位增强，最能提升论文创新点。 |
| 实验闭环固化 | 5 | 2 | 1 | 主要是数据集版本、语料版本、报告模板和归档规范，收益高、风险低。 |
| 生成约束增强 | 4 | 2 | 2 | 本轮已补回答骨架和 citation coverage 自检，后续可继续做 section-level prompt 微调。 |

### 2.3 替代方案取舍

- 没有优先用 LangChain：不是不会，是当前仓库更偏向手写编排，便于演示、调试和可复现。
- 没把 Chroma 当唯一主路径：因为默认演示模式更重视“一定能跑起来”，memory + hash fallback 更稳。
- 没上生产级权限和复杂向量服务：因为当前目标是毕设答辩闭环，不是公网法律服务平台。

## 3. Plan（规划建议）

### 3.1 已完成的整改

1. 统一回答模板，补“结论 / 依据 / 风险提示 / 下一步建议”。
2. 增加 citation coverage 自检，避免正文完全不挂引用编号时还强行展示引用列表。
3. `/legal-shell` 降级为兼容说明页，避免与 `/chat` 主入口抢定位。
4. 补聊天路由和文档路由集成测试，覆盖问答、流式失败兜底、导入、索引和状态查询。
5. 补 chunker 的款/项跨窗测试，补 experiment 的版本字段断言。
6. 升级专项评测脚本，让在线报告可带出 dataset/corpus/chunk/rerank 版本信息。

### 3.2 仍建议继续推进的原子级步骤

1. 重新运行 `scripts/run_labor_special_benchmark.py`，刷新 `docs/labor-special-benchmark.md/.json`。
2. 重新运行 `scripts/labor_demo_acceptance.py`，刷新验收报告里的知识库名称和时间戳。
3. 补一页答辩 PPT 或 Markdown，把默认演示模式和 ML 模式的差异单独列出来。
4. 若时间允许，再加 1 组浏览器级最小 E2E，覆盖登录 -> 发送问题 -> 打开引用。

## 4. Execute（执行反馈）

### 4.1 当前实现质量判断

- 结论：这不是空壳 demo，主链路已经能跑，且检索、workflow、引用、会话、实验都不是摆设。
- 代码质量最大的 4 类问题：
  - 文档/实现叙事漂移：开题、README、旧入口、实验产物之间曾经口径不齐。
  - 实验闭环不够硬：旧报告没完整写版本信息，导致可复现性表达不够强。
  - 测试层级偏单元：之前主要是 service/core 层，本轮才把接口层补上。
  - 工程化保底手段偏毕设式：fallback 和运行时 schema 演进很务实，但要诚实说明边界。

### 4.2 本轮整改后的评价

- 回答层现在更像“可交付产品输出”，不会再一会儿像摘要、一会儿像口语聊天。
- Citation coverage 自检补上后，引用列表与正文关系更清楚，答辩展示更稳。
- `legal-shell` 不再冒充主页面，叙事口径干净了。
- 路由级测试补齐后，“导入 / 索引 / 问答 / 流式失败兜底”有了更直接的工程证据。

## 5. Review（整体回顾）

### 5.1 总体评分（100 分）

| 维度 | 分数 | 说明 |
| --- | ---: | --- |
| 需求闭环 | 24 / 25 | 主链路已经完整，FR-10 的实验与报告治理仍有收口空间。 |
| 创新与研究价值 | 22 / 25 | workflow + 混合检索 + 引用高亮是亮点，但论文表述必须继续收口。 |
| 工程实现 | 21 / 25 | 架构清晰、能跑、可演示；但 schema 演进和部分 fallback 仍是毕设式取舍。 |
| 测试与文档一致性 | 20 / 25 | 本轮补强后明显改善，但旧验收/benchmark 产物还需重新生成。 |

**总分：87 / 100**

### 5.2 最大风险点

最大风险点不是“代码完全不可用”，而是“论文叙事与实验可复现性如果不统一，会被老师抓住反复追问”。

### 5.3 最终优化优先级

1. 文档与实现一致性
2. 实验集与评测报告固化
3. 回答结构与引用可信度
4. 集成测试补强
5. 法律结构化切分深化

### 5.4 修改后可达到的优秀标准

- 能稳定演示，且入口、模式、知识库、workflow 和评测说法一致。
- 能解释为什么用了手写编排、为什么默认不是最重的 ML 方案。
- 能拿出带版本信息的实验结果，而不是只有一张结论表。
- 能证明回答可追溯、引用可查看、失败路径有兜底。
- 能诚实说明局限，不把毕设原型硬吹成生产平台。
