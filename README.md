# vue3-llm-fullstack
基于 Vue3 + TypeScript + Rsbuild + FastAPI 搭建的大模型应用全栈项目，集成流式对话、RAG 知识库、文档解析、本地 Ollama 私有化模型能力。

## 技术栈
### 前端
- Vue3 + TypeScript
- Rsbuild 工程化构建
- Tailwind CSS
- SSE / WebSocket 流式输出
- Markdown 渲染、文档上传解析
### 后端
- Python3 + FastAPI
- LLM API 对接（通义千问 / DeepSeek / GLM）
- RAG 检索增强：文本分片、Embedding、Chroma 向量库
- Ollama 本地开源大模型私有化部署
- 文件解析：PDF/Word 文本提取

## 核心功能
1. AI 流式对话，打字机实时输出渲染
2. 多会话管理、对话历史持久化
3. 知识库上传、文档切片、向量检索问答
4. 支持公有云大模型 & 本地 Ollama 离线模型双模式
5. 长文本渲染性能优化、请求限流与异常监控
6. 基于 Function Call 工具调用扩展 Agent 能力

## 适用场景
企业内部知识库问答、AI 智能答疑平台、教育类大模型交互系统
