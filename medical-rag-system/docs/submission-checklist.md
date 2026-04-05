# 提交冻结清单

这份清单用于把仓库从“开发现场”收敛成“可提交毕设版本”。

## 1. 代码与仓库

- 只保留代码、文档、正式实验产物
- 清理本地临时目录、日志、数据库残留、cookies 文件
- 确认 `.gitignore` 已覆盖本地运行痕迹
- 不要把 `.tmp`、`.local-pgdata`、`.cookies.txt`、前端临时日志一起交

## 2. 文档口径

- README、前端 README、答辩速览、项目文档中的技术栈保持一致
- 统一使用 `/login -> /chat -> /knowledge` 作为正式入口
- 明确区分“演示模式”和“ML 增强模式”
- 明确区分 `demo profile` 和 `paper profile`

## 3. 实验材料

- 至少保留：
  - `docs/labor-rule-module-benchmark.*`
  - `docs/labor-system-evaluation.*`
  - `docs/labor-retrieval-benchmark.*`
  - `docs/browser-e2e-smoke.md`
- 如做论文增强实验，再补：
  - `docs/paper-labor-system-evaluation.*`
  - `docs/paper-labor-retrieval-benchmark.*`
- 所有正式 JSON 应包含：
  - `schema_version`
  - `dataset_version`
  - `corpus_version`
  - `chunk_strategy_version`
  - `runtime_profile`
  - 实际 `embedding / rerank / fallback`

## 4. 验证命令

```powershell
python -m unittest discover backend/tests
npm test -- --runInBand
npm --prefix frontend run test:e2e
python scripts/run_labor_rule_module_benchmark.py
```

如以 Docker 为正式交付路径，再执行：

```powershell
docker compose up -d --build
python scripts/labor_demo_acceptance.py --mode api
```

如需快速补一份 system evaluation 抽样报告，可执行：

```powershell
python scripts/run_labor_system_evaluation.py --dataset scripts/labor_paper_dataset.json --limit 12 --report-path docs/paper-labor-system-evaluation.md --json-path docs/paper-labor-system-evaluation.json
```

## 5. 答辩时的四句硬标准

- 主功能闭环能跑
- 文档口径和代码一致
- 实验知道自己证明了什么，也知道没证明什么
- 提交物是冻结版本，不是开发现场
