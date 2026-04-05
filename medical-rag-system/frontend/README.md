# 法律辅助咨询 RAG 系统前端

本前端基于 Next.js 14 构建，服务于“法律辅助咨询 RAG 系统”的 Web 演示端，当前主场景为中国劳动争议咨询。

## 核心能力

- 登录、注册、知识库切换
- 会话式法律问答
- RAG 引用回溯与摘录查看
- 劳动争议 workflow 阶段栏与办案面板
- 案情档案补充与缺失字段提示
- 咨询纪要复制与 TXT 导出
- 知识库分类预设与文档管理

> 本系统仅提供法律信息辅助，不构成正式法律意见。

## 技术栈

- Next.js 14 (App Router) + TypeScript
- Tailwind CSS + Radix/shadcn + lucide-react
- framer-motion
- Jest

## 启动

默认以仓库根目录的 Docker Compose 启动整个项目。

如需单独启动前端：

```bash
cd frontend
npm install
npm run dev
```

默认访问地址：

- `http://localhost:3000/login`
- `http://localhost:3000/chat`
- `http://localhost:3000/knowledge`

说明：

- `/chat` 是正式演示入口。
- `/legal-shell` 已降级为兼容说明页，不再承担主工作台职责。
- 演示时只建议展示 `/login -> /chat -> /knowledge` 这条链路。

## 常用命令

```bash
npm test -- --runInBand
npm run build
```

## 构建说明

- 当前仓库以 Docker 构建前端作为正式交付路径。
- 在部分 Windows 本地环境下，直接执行 `npm run build` 可能触发 Next.js worker 的 `spawn EPERM`。
- 若答辩或交付需要“构建通过”的硬证据，优先使用 Docker 构建日志和容器健康检查，不建议把本地桌面环境差异当成项目缺陷。

## 目录约定

```text
frontend/
├── app/
│   ├── chat/            # 聊天工作台与劳动 workflow 页面
│   ├── knowledge/       # 知识库管理
│   ├── login/           # 登录页
│   └── register/        # 注册页
├── components/          # 通用组件
├── lib/
│   ├── api/             # 前后端接口契约
│   ├── chat/            # workflow label、导出 helper、消息状态映射
│   ├── knowledge/       # 分类预设与知识库工具
│   └── session/         # 登录态与本地缓存
└── scripts/
    └── build.js         # 构建脚本
```

## 验收关注点

- `/chat` 页面会固定渲染案情档案卡片和 workflow 面板
- `chat` / `chat_stream` 的 workflow 元数据需要映射到前端消息状态
- 咨询纪要导出文件名格式固定为 `咨询纪要-YYYYMMDD-HHmmss.txt`
- 演示时建议搭配 `docs/labor-demo-kb` 中的分类化演示知识库使用
