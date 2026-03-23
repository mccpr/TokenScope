@echo off
REM TokenScope Backend 启动脚本

cd /d %~dp0
echo 启动TokenScope后端服务...
echo 后端运行在 http://localhost:8000
echo 按 Ctrl+C 停止服务
python main.py
