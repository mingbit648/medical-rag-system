# 启动文档

本文档只覆盖当前仓库的实际启动方式。默认目标是快速拉起“法律辅助咨询 RAG 系统”的 Docker 演示环境，主场景为中国劳动争议。

## 1. 前置条件

- Docker Desktop
- PowerShell

建议先确认：

```powershell
docker version
docker compose version
```

## 2. 默认 Docker 启动

推荐命令：

```powershell
cd <repo-root>
$env:BOOTSTRAP_ADMIN_PASSWORD='请改成你自己的强密码'
docker compose up -d --build
```

默认行为：

- 启动 `postgres`
- 构建并启动 `backend`
- 构建并启动 `backend-worker`
- 构建并启动 `frontend`
- 后端默认使用演示优先配置：内存向量检索 + 稳定 hash embedding + 启发式 rerank
- 聊天主链默认使用 `LangChain Runnable` 编排；如需对照旧实现，可设置 `$env:BACKEND_ORCHESTRATION_BACKEND='legacy'`
- 该默认模式适合演示闭环、接口联调和工程验收，不应直接当成“真实 embedding + Cross-Encoder”实验结论

查看状态：

```powershell
docker compose ps
```

健康检查：

```powershell
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:3000/
```

访问地址：

- 前端首页：`http://localhost:3000`
- 聊天工作台：`http://localhost:3000/chat`
- 知识库管理：`http://localhost:3000/knowledge`
- 后端健康检查：`http://localhost:8001/health`

入口说明：

- `/login` 是正式登录入口
- `/chat` 是正式演示入口
- `/knowledge` 负责知识库导入、分类与索引管理
- `/legal-shell` 只保留为历史兼容说明页，不再作为主演示页面

## 3. 管理员账号说明

Docker Compose 当前仍支持 bootstrap 管理员账号，便于演示环境初始化，但仓库不再内置默认密码。

- `BOOTSTRAP_ADMIN_EMAIL`
- `BOOTSTRAP_ADMIN_PASSWORD`
- `BOOTSTRAP_ADMIN_DISPLAY_NAME`
- `AUTH_COOKIE_SECURE`

要求：

- 首次启动前必须显式设置 `BOOTSTRAP_ADMIN_PASSWORD`
- `AUTH_COOKIE_SECURE=auto` 会在开发环境自动关闭 `Secure`，在生产环境自动开启
- 如果数据库里已经存在管理员账号，后端不会再强制创建 bootstrap 管理员

## 4. ML 增强模式

如需启用真实 embedding / Cross-Encoder：

```powershell
cd <repo-root>
$env:BOOTSTRAP_ADMIN_PASSWORD='请改成你自己的强密码'
$env:BACKEND_INSTALL_ML='true'
$env:BACKEND_EMBEDDING_PROVIDER='siliconflow'
$env:BACKEND_RERANK_PROVIDER='siliconflow'
$env:LLM_PROVIDER='siliconflow'
$env:DEFAULT_LLM_MODEL='Qwen/Qwen2.5-7B-Instruct'
docker compose up -d --build
```

说明：

- 会额外安装 `requirements-ml.txt`
- 首次构建会明显更慢
- 适合论文/答辩中的算法对比实验；当前终版推荐按 `SiliconFlow embedding + SiliconFlow rerank` 留档，并同步记录实际 `embedding_provider / embedding_model / rerank_provider / rerank_model` 及 fallback 情况
- 聊天生成默认跟随后端 `LLM_PROVIDER / DEFAULT_LLM_MODEL`；如果未配置可用 LLM key，流式回答会停在 `metadata/token` 后直接报错，不能作为论文终版结果
- 可通过 `GET /health`、验收报告和专项评测报告确认当前模式是否真的是 `ML 增强`
- 重新生成专项评测报告时，脚本会额外记录 `dataset_version / corpus_version / chunk_strategy_version / rerank 实际生效方式`

### `paper` 语料目录说明

`paper profile` 的法规原文目录不要求提交到仓库。当前导入脚本按以下顺序解析：

1. `--docs-dir`
2. 环境变量 `LEGAL_RAG_PAPER_DOCS_DIR`
3. 仓库外层 `国家法律法规数据`
4. `../medical-rag-materials-archive/国家法律法规数据`

如果你的法规原文放在资料归档目录中，可直接复用第 4 种路径完成本地重跑；该资料目录本身不应推送。

## 5. 工程检查

完整检查链：

```powershell
cd <repo-root>
python scripts/check_all.py
```

劳动争议演示验收：

```powershell
python scripts/labor_demo_acceptance.py --mode api
```

劳动争议规则模块评测：

```powershell
python scripts/run_labor_rule_module_benchmark.py
```

劳动争议系统端到端评测：

```powershell
python scripts/run_labor_system_evaluation.py
```

四组检索对比实验：

```powershell
python scripts/run_experiment.py --repeat 3
```

论文语料专项评测：

```powershell
python scripts/build_labor_paper_dataset.py
python scripts/run_paper_system_evaluation.py
python scripts/run_paper_retrieval_benchmark.py --repeat 3
```

兼容入口摘要：

```powershell
python scripts/run_labor_special_benchmark.py
```

语料导入：

```powershell
python scripts/seed_documents.py --profile demo
python scripts/seed_documents.py --profile paper --paper-scope full
```

Alembic 基线迁移：

```powershell
cd <repo-root>\backend
alembic -c alembic.ini upgrade head
```

## 6. 常见问题

### 构建卡在 `pip install`

- 默认先使用基础模式，不要无脑开 ML
- 如果开启 ML，首次构建慢是正常现象

### 本地 `npm run build` 出现 `spawn EPERM`

- 这通常是 Windows 本地桌面环境中的 Next.js worker 拉起限制，不等于项目代码编译失败
- 正式交付时优先使用 Docker 构建日志和容器健康检查作为前端构建证据

### 端口冲突

- `3000`：前端
- `5432`：PostgreSQL
- `8001`：后端

### 管理员无法登录

- 检查 `.env` 或 `docker-compose.yml` 中的 bootstrap 账号配置
- 查看后端日志：

```powershell
docker compose logs backend --tail 200
```
