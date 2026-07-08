#!/usr/bin/env bash
set -e

# ============================================
# AI 智能答疑平台 - 启动脚本
# 分别启动前端 Rsbuild 开发服务器和后端 FastAPI
# ============================================

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRONTEND_DIR="$ROOT_DIR/frontend"
BACKEND_DIR="$ROOT_DIR/backend"

echo "========================================"
echo "  AI 智能答疑平台 - 开发环境启动"
echo "========================================"

# 1. 检查 Python 虚拟环境
if [ ! -d "$BACKEND_DIR/venv" ]; then
    echo "[后端] 创建 Python 虚拟环境..."
    python3 -m venv "$BACKEND_DIR/venv"
fi

echo "[后端] 安装依赖..."
"$BACKEND_DIR/venv/bin/pip" install -r "$BACKEND_DIR/requirements.txt" -q

# 2. 检查前端依赖
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
    echo "[前端] 安装依赖..."
    cd "$FRONTEND_DIR" && pnpm install
fi

# 3. 启动后端
echo "[后端] 启动 FastAPI 服务 (端口: 8000)..."
cd "$BACKEND_DIR"
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# 4. 启动前端
echo "[前端] 启动 Rsbuild 开发服务器 (端口: 3000)..."
cd "$FRONTEND_DIR"
npx rsbuild dev &
FRONTEND_PID=$!

echo ""
echo "========================================"
echo "  启动完成！"
echo "  前端: http://localhost:3000"
echo "  后端: http://localhost:8000"
echo "  API 文档: http://localhost:8000/docs"
echo "  按 Ctrl+C 停止所有服务"
echo "========================================"

# 捕获退出信号
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" SIGINT SIGTERM
wait
