# 答辩运行模式说明

这份文档专门用于答辩时统一口径，避免把“默认演示模式”和“论文实验模式”混说。

## 1. 演示模式

- 目标：优先保证 Docker 默认可复现、可验收、可演示
- 推荐用途：
  - 登录 -> 聊天 -> 引用 -> 工作台 -> 知识库 的闭环展示
  - 演示知识库的固定场景验收
  - 最小系统回归
- 默认配置：
  - `VECTOR_DB_BACKEND=memory`
  - `EMBEDDING_PROVIDER=hash`
  - `RERANK_PROVIDER=heuristic`
- 口径限制：
  - 可以说“系统在受控劳动争议演示语料上完成闭环验证”
  - 不要说“该模式代表最终最优算法表现”

## 2. ML 增强模式

- 目标：为论文或答辩中的算法效果对比提供更接近真实模型的运行路径
- 推荐用途：
  - 检索对比实验
  - `paper profile` 语料评测
  - embedding / rerank 实际生效方式说明
  - citation 人工抽检与 chunk 标注前的候选生成
- 推荐配置：
  - `BACKEND_INSTALL_ML=true`
  - `BACKEND_EMBEDDING_PROVIDER=siliconflow`
  - `BACKEND_RERANK_PROVIDER=siliconflow`
- 口径要求：
  - 必须记录实际 `embedding / rerank / fallback`
  - 若发生 fallback，只能按 fallback 后的真实运行配置引用结果
  - `paper profile` 若已升级数据集版本，必须同步重跑报告；旧报告只能当历史快照
  - 当前论文终版若采用 `SiliconFlow 全量` 口径，应确保 `embedding_runtime / rerank_runtime` 的 `effective_provider` 均为 `siliconflow`

## 3. 老师最容易追问的点

- 为什么默认不是最强模型配置：
  - 因为毕设演示先要求系统稳定跑通，再讨论算法增强。
- 为什么还保留 hash / heuristic fallback：
  - 为了避免无 key、无模型依赖时系统直接失效。
- 为什么同一仓库有两类报告：
  - 因为规则模块、系统端到端、检索对比证明的是三种不同问题，不能混成一个结论。

## 4. 一句话模板

- 演示模式：
  - “默认 Docker 路径优先保证系统可复现和答辩演示闭环，不直接用于宣称最佳算法效果。”
- ML 增强模式：
  - “论文里的检索效果对比需要切换到增强模式，并记录实际 embedding、rerank 和 fallback 情况。”
