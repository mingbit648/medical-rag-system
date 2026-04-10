# 法律辅助咨询 RAG 系统

面向中国劳动争议场景的法律辅助咨询系统，包含知识库导入、混合检索、引用回溯、劳动争议 workflow、咨询纪要导出与实验评测能力。

> 本系统仅提供法律信息辅助，不构成正式法律意见。

## 当前定位

本仓库当前按毕业设计演示版收口，重点保证：

- Docker 默认启动可复现
- 劳动争议 workflow 可演示
- 知识库分类与推荐材料可控
- 检索和 workflow 有量化评测
- 前后端与测试链路具备基本工程闭环
- 数据集、实验报告与人工抽检口径可单独留档

默认 Docker 启动优先保证演示闭环与可复现工程链路：

- 检索默认使用演示优先配置：内存向量库 + 稳定 hash embedding + 启发式 rerank
- 若要做论文/答辩中的算法效果对比，请切换到 `STARTUP.md` 中的 ML 增强模式，并在报告中明确记录实际运行配置与 fallback 情况

当前正式演示入口已经统一为：

- `/login`：登录
- `/chat`：聊天工作台、workflow、案情档案、引用查看
- `/knowledge`：知识库管理

`/legal-shell` 仅保留为兼容说明页，不再作为主入口。

## 核心模块

- 后端：FastAPI + PostgreSQL，负责知识库、检索、聊天、workflow、实验评测
- 聊天主链：已切换为 LangChain Runnable 编排；混合检索、重排序、引用溯源与劳动争议 workflow 仍保持项目自研实现
- 前端：Next.js 14，负责聊天工作台、workflow 面板、案情档案、知识库管理
- 脚本：验收报告、一键检查、规则模块评测、系统评测、检索实验归档、语料导入

## 默认启动方式

默认使用 Docker。首次启动前请先显式设置 bootstrap 管理员密码，仓库不再内置默认口令：

```bash
$env:BOOTSTRAP_ADMIN_PASSWORD='请改成你自己的强密码'
docker compose up -d --build
```

启动后访问：

- 前端：`http://localhost:3000`
- 后端健康检查：`http://localhost:8001/health`

详细说明见 [STARTUP.md](./STARTUP.md)。

## 运行模式

演示模式：

```bash
$env:BOOTSTRAP_ADMIN_PASSWORD='请改成你自己的强密码'
$env:BACKEND_INSTALL_ML='false'
$env:BACKEND_EMBEDDING_PROVIDER='hash'
$env:BACKEND_RERANK_PROVIDER='heuristic'
docker compose up -d --build
```

ML 增强模式：

```bash
$env:BOOTSTRAP_ADMIN_PASSWORD='请改成你自己的强密码'
$env:BACKEND_INSTALL_ML='true'
$env:BACKEND_EMBEDDING_PROVIDER='siliconflow'
$env:BACKEND_RERANK_PROVIDER='siliconflow'
$env:LLM_PROVIDER='siliconflow'
$env:DEFAULT_LLM_MODEL='Qwen/Qwen2.5-7B-Instruct'
docker compose up -d --build
```

当前运行模式可通过 `GET /health` 查看，前端聊天工作台头部也会显示模式标签。

聊天主链编排后端默认配置为 `langchain`，Docker 环境如需回滚到旧实现，可设置 `BACKEND_ORCHESTRATION_BACKEND=legacy`。

建议答辩时这样描述两种模式：

- 演示模式：优先保证 Docker 默认可复现、可验收、可演示。
- ML 增强模式：优先用于论文/答辩中的效果对比，必须记录实际 `embedding / rerank / fallback`。
- 聊天模型默认跟随后端 `LLM_PROVIDER / DEFAULT_LLM_MODEL`；前端不会再把请求强制写回 `deepseek-chat`。

## 默认演示场景

- 未签劳动合同
- 被辞退 / 经济补偿
- 拖欠工资
- 劳动仲裁流程
- 咨询纪要 / 文书模板

演示知识库素材见 [docs/labor-demo-kb/README.md](./docs/labor-demo-kb/README.md)。

论文扩展语料与导入说明见 [docs/corpus-profiles.md](./docs/corpus-profiles.md)。

如需重跑 `paper profile`，仓库默认会按以下优先级查找 `国家法律法规数据`：

- 显式传入 `python scripts/seed_documents.py --profile paper --docs-dir <path>`
- 环境变量 `LEGAL_RAG_PAPER_DOCS_DIR`
- 仓库外层 `国家法律法规数据`
- 资料归档目录 `../medical-rag-materials-archive/国家法律法规数据`

说明：

- 资料归档目录可作为本地复跑输入，但不属于需要推送的代码仓内容。
- 论文最终引用的 `paper profile` 结果应对应 `paper_dataset_v2 + SiliconFlow 全量` 的最新重跑结果。
- 若聊天生成链也走 `SiliconFlow`，需同时设置 `LLM_PROVIDER=siliconflow` 和可用的 `DEFAULT_LLM_MODEL`，再用 `GET /health` 与专项报告交叉确认运行模式。

当前 `paper profile` 数据集已经升级为 `v2`：

- 保留 `95` 条模板扩展样本，维持原有对比稳定性
- 追加 `22` 条手工独立问句，降低“全是模板改写”的质疑风险
- 在数据集文件头显式记录 `collection_method / annotation_level / labeler / reviewer / source_type`

注意：

- 数据集升级后，旧的 `paper` 报告会自动成为历史快照。
- 若论文或答辩要引用 `paper profile` 结论，应重新执行 `run_paper_system_evaluation.py` 与 `run_paper_retrieval_benchmark.py`，不要继续沿用旧版本结果。

## 工程检查

本地可执行：

```bash
python scripts/check_all.py
```

该脚本会依次执行：

- 后端单测
- 前端单测
- 前端构建
- Docker 启动与健康检查
- 登录与聊天最小冒烟

说明：

- 本地直接执行 `npm run build` 在部分 Windows 环境下可能触发 `Next` worker 的 `spawn EPERM`。
- 这类 `spawn EPERM` 不作为 Windows 本机上的代码失败判据；正式交付建议以 Docker 构建和容器健康检查作为前端构建证据。
- 浏览器级 UI 闭环可通过 `cd frontend && npm run test:e2e` 留档，详见 `docs/browser-e2e-smoke.md`。
- 当前浏览器级 E2E 已覆盖 3 条链路：主闭环、无证据降级、原文打开失败兜底与知识库切换连续性。

## 文档索引

- [STARTUP.md](./STARTUP.md)：启动与环境说明
- [docs/defense-overview.md](./docs/defense-overview.md)：答辩速览
- [docs/defense-runtime-modes.md](./docs/defense-runtime-modes.md)：演示模式 / ML 增强模式统一口径
- [docs/evaluation-protocol.md](./docs/evaluation-protocol.md)：评测口径与主测试集说明
- [docs/corpus-profiles.md](./docs/corpus-profiles.md)：演示语料 / 论文语料说明
- [docs/submission-checklist.md](./docs/submission-checklist.md)：提交冻结清单
- [docs/browser-e2e-smoke.md](./docs/browser-e2e-smoke.md)：浏览器级 UI 闭环冒烟
- [docs/implementation-gap.md](./docs/implementation-gap.md)：实现与开题差异说明
- [../medical-rag-materials-archive/RIPER-5审查与整改报告.md](../medical-rag-materials-archive/RIPER-5审查与整改报告.md)：RIPER-5 审查与整改报告
- [docs/labor-demo-acceptance-report.md](./docs/labor-demo-acceptance-report.md)：演示验收记录
- [docs/labor-demo-kb/README.md](./docs/labor-demo-kb/README.md)：演示知识库清单
- [docs/labor-rule-module-benchmark.md](./docs/labor-rule-module-benchmark.md)：规则模块评测
- [docs/labor-system-evaluation.md](./docs/labor-system-evaluation.md)：系统端到端评测
- [docs/labor-retrieval-benchmark.md](./docs/labor-retrieval-benchmark.md)：四组检索对比实验
- [docs/paper-labor-system-evaluation.md](./docs/paper-labor-system-evaluation.md)：paper profile 系统评测抽样报告
- [docs/paper-labor-retrieval-benchmark.md](./docs/paper-labor-retrieval-benchmark.md)：paper profile 检索对比实验
- [docs/citation-audit-sheet.md](./docs/citation-audit-sheet.md)：citation 人工抽检表
- [scripts/generate_label_candidates.py](./scripts/generate_label_candidates.py)：chunk 标注候选生成脚本
- [docs/labor-special-benchmark.md](./docs/labor-special-benchmark.md)：兼容摘要入口
