#!/bin/bash
# TokenScope Frontend 启动脚本

cd "$(dirname "$0")"
echo "安装前端依赖..."
npm install
echo ""
echo "启动前端开发服务器..."
echo "前端运行在 http://localhost:10000"
echo "按 Ctrl+C 停止服务"
npm run dev
