#!/bin/bash
set -e

# 直播招聘 AI 助手 - 一键启动脚本
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

# 修复 macOS libexpat 兼容性问题
export DYLD_LIBRARY_PATH="/opt/homebrew/opt/expat/lib:$DYLD_LIBRARY_PATH"

# 创建必要目录
mkdir -p data logs

# 虚拟环境
if [ ! -d ".venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv .venv
fi
source .venv/bin/activate

# 安装依赖
if [ ! -f ".venv/.installed" ]; then
    echo "📥 安装依赖..."
    pip install -r requirements.txt -q
    playwright install chromium 2>/dev/null || echo "⚠️ Playwright 浏览器安装失败，可稍后手动运行: playwright install chromium"
    touch .venv/.installed
    echo "✅ 依赖安装完成"
fi

# 加载 .env 文件
if [ -f ".env" ]; then
    set -a; source .env; set +a
fi

# 检查 API Key
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "⚠️  未设置 ANTHROPIC_API_KEY"
    echo "   请复制 .env.example 为 .env 并填入你的 Claude API Key"
    echo "   或运行: export ANTHROPIC_API_KEY=sk-ant-xxxx"
fi

# 初始化数据库
echo "🗄️  初始化数据库..."
python3 -c "from app.database.connection import init_db; import asyncio; asyncio.run(init_db())" 2>/dev/null || \
python3 -c "from app.database.connection import init_db; import asyncio; asyncio.run(init_db())"

# 启动服务
echo ""
echo "🚀 启动服务: http://localhost:8000"
echo ""
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 2>&1 | tee -a logs/app.log
