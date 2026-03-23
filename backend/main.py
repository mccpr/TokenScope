"""
TokenScope Backend - FastAPI 主应用
"""

import logging
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import json

from src.api import router as api_router

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

# WebSocket 连接管理器
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f'WebSocket 连接数: {len(self.active_connections)}')

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        logger.info(f'WebSocket 断开连接，剩余连接数: {len(self.active_connections)}')

    async def broadcast(self, message: dict):
        """广播消息到所有连接的客户端"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f'发送消息失败: {e}')
                disconnected.append(connection)

        # 移除断开连接的客户端
        for conn in disconnected:
            self.disconnect(conn)

manager = ConnectionManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info('TokenScope backend starting...')
    # 初始化代码
    yield
    # 清理代码
    logger.info('TokenScope backend shutting down...')

# 创建 FastAPI 应用
app = FastAPI(
    title='TokenScope API',
    description='OpenClaw Token 成本白盒分析与优化平台 API',
    version='1.0.0',
    lifespan=lifespan,
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],  # TODO: 开发时允许所有，生产应该限制
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 注册路由
app.include_router(api_router)

@app.get('/')
async def root():
    """根端点"""
    return {
        'service': 'TokenScope',
        'version': '1.0.0',
        'status': 'running',
    }

# ==================== WebSocket 端点 ====================

@app.websocket('/ws/realtime/default')
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket 实时推送端点
    推送浪费告警、优化建议、预算告警等实时数据
    """
    await manager.connect(websocket)
    try:
        while True:
            # 接收客户端消息
            data = await websocket.receive_text()
            logger.info(f'[WebSocket] 收到消息: {data}')

            # 简单的心跳响应
            try:
                message = json.loads(data)
                if message.get('type') == 'ping':
                    await websocket.send_json({
                        'type': 'pong',
                        'timestamp': str(__import__('datetime').datetime.utcnow()),
                    })
            except Exception as e:
                logger.error(f'处理消息失败: {e}')
                # 发送错误响应
                await websocket.send_json({
                    'type': 'error',
                    'message': f'处理消息失败: {str(e)}',
                })
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info('[WebSocket] 客户端断开连接')
    except Exception as e:
        logger.error(f'[WebSocket] 异常: {e}')
        manager.disconnect(websocket)

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'main:app',
        host='0.0.0.0',
        port=8000,
        reload=True,
    )
