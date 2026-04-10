# 浏览器级闭环冒烟验证

本项目当前保留三条浏览器级 E2E，用于给答辩材料提供“真实 UI 闭环 + 关键兜底路径”证据，而不是只停留在 API 冒烟。

## 覆盖链路

- 主闭环：
  - 注册普通用户
  - 进入聊天工作台
  - 切换到系统知识库 `默认知识库`
  - 发起劳动争议问题咨询
  - 打开引用摘录弹层
  - 打开原文查看页
  - 检查案件工作台已生成可编辑内容
- 无证据降级：
  - 创建空私有知识库
  - 发起法律问题咨询
  - 验证前端展示 `legal_without_evidence` 提示，不伪造引用
- 兜底与连续性：
  - 模拟 `open-target` 返回冲突错误
  - 验证前端给出“原文暂不可用”反馈
  - 在系统库和私有库之间切换后，原有会话仍可继续查看

## 代码位置

- 用例文件：
  - `frontend/e2e/browser-smoke.spec.ts`
  - `frontend/e2e/empty-kb-no-evidence.spec.ts`
  - `frontend/e2e/kb-switch-citation-fallback.spec.ts`
- 配置文件：`frontend/playwright.config.ts`

## 执行命令

在前后端服务已启动后执行：

```bash
cd frontend
npm run test:e2e
```

如需指定地址：

```bash
cd frontend
set E2E_BASE_URL=http://127.0.0.1:3000
npm run test:e2e
```

## 运行前提

- 推荐使用 Docker 启动正式答辩环境
- 本地存在 Microsoft Edge 浏览器
- 前端通过 `@playwright/test` 直接调用系统 Edge，不依赖单独下载浏览器内核

## 最近一次留档结果

- 执行日期：`2026-04-11`
- Docker 同步构建：`docker compose up -d --build`
- 运行模式：`演示优先` / embedding=`hash` / rerank=`heuristic` / llm=`mock-local`
- 浏览器冒烟命令：`cd frontend && npm run test:e2e`
- 结果：`3 passed`
- 本次验证使用普通注册用户切换到系统知识库，避免把管理员口令写入测试流程

## 答辩口径

- 这些用例证明的是“前端真实操作链路闭环可跑，且关键失败路径有明确提示”
- 它们不替代系统评测，也不证明模型效果优于外部基线
- 它们主要补足“登录、知识库切换、问答、引用查看、无证据降级、原文打开兜底、案件工作台”这一组工程证据
