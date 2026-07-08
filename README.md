# AI 智能答疑平台

基于 Vue3 + TypeScript + Rsbuild + FastAPI 搭建的教育 RAG 智能答疑平台，集成流式对话、知识库检索、手写答题、Canvas 数学公式绘制等教育场景功能。

## 技术栈

### 前端

| 技术 | 用途 |
|------|------|
| Vue 3 + TypeScript | UI 框架 |
| Rsbuild | 构建工具（替代 Webpack） |
| Tailwind CSS | 原子化样式 |
| Pinia | 状态管理 |
| Vue Router | 路由管理 |
| SSE | 流式输出（打字机效果） |
| Canvas | 手写答题、数学竖式绘制 |
| KaTeX / marked | LaTeX 公式渲染 + Markdown 渲染 |

### 后端

| 技术 | 用途 |
|------|------|
| Python 3 + FastAPI | Web 框架 |
| SQLAlchemy (async) + aiosqlite | ORM + SQLite 数据库 |
| ChromaDB | 向量知识库 |
| MarkItDown + PyMuPDF | 文档解析 |
| httpx | LLM API 异步请求 |
| loguru | 日志监控 |
| Ollama SDK | 本地大模型接入 |

## 项目结构

```
vue3-llm-fullstack/
├── .env                    # 环境变量模板
├── start.sh                # 一键启动脚本
├── frontend/               # 前端工程
│   ├── src/
│   │   ├── router/         # 路由配置（对话/知识库/手写答题/设置）
│   │   ├── stores/         # Pinia 状态管理
│   │   ├── views/          # 页面组件
│   │   ├── components/     # 通用组件
│   │   ├── utils/          # 工具函数（请求封装等）
│   │   └── styles/         # 全局样式
│   ├── rsbuild.config.ts   # Rsbuild 配置
│   └── tailwind.config.ts  # Tailwind 配置
├── backend/                # 后端工程
│   ├── main.py             # FastAPI 入口
│   ├── config.py           # 配置管理
│   ├── database/           # 数据库模型 & 会话管理
│   ├── routers/            # 路由（chat/knowledge/exercise/settings）
│   ├── services/           # 业务服务（LLM/RAG/Ollama）
│   └── utils/              # 工具（日志等）
```

## 快速开始

### 前置要求

- Node.js >= 18
- Python >= 3.10
- （可选）Ollama 本地服务

### 安装 & 启动

```bash
# 1. 配置环境变量
cp .env backend/.env
# 编辑 .env 中的 LLM_PROVIDER、API Key 等配置

# 2. 安装前端依赖
cd frontend && pnpm install

# 3. 安装后端依赖
cd ../backend && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt

# 4. 启动开发服务（前端 :3000 + 后端 :8000）
cd .. && bash start.sh

# 或分别启动：
# 前端: cd frontend && npm run dev
# 后端: cd backend && source venv/bin/activate && uvicorn main:app --reload
```

### 访问地址

- 前端页面: http://localhost:3000
- API 文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/api/health

## 核心功能

1. **AI 流式对话** - SSE 打字机实时输出，多会话管理
2. **RAG 知识库** - 文档上传（PDF/Word/MD/TXT）、文本切片、向量检索增强问答
3. **手写答题** - Canvas 手写板 + OCR 识别对接
4. **错题本** - 自动收录错题、知识点标签、错因分析
5. **LLM 双模式** - 公有云 API（通义千问/DeepSeek/GLM）+ 本地 Ollama 自由切换

## 性能优化

- 前端路由懒加载（`defineAsyncComponent`）
- Rsbuild 分包策略（`split-by-experience`）
- 长文本分片渲染
- 后端 LLM 超时/重试机制
- 日志分级监控
