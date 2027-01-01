"""P28: 画面に見せる窓口。rosbridge の JSON は出てこない.

起動: uv run uvicorn main:app --port 8000
"""

import asyncio
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect

from bridge import Bridge, NotConnectedError, PatrolRunningError

STATE_INTERVAL_SEC = 0.2

bridge = Bridge(os.environ.get('ROSBRIDGE_URL', 'ws://127.0.0.1:9090'))


@asynccontextmanager
async def lifespan(app):
    """起動している間、rosbridge との通信を裏で動かし続ける."""
    task = asyncio.create_task(bridge.run())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan)


@app.get('/api/state')
async def get_state():
    """つながっているか・位置・巡回の様子."""
    return bridge.state()


@app.get('/api/map')
async def get_map():
    """地図."""
    if bridge.map is None:
        raise HTTPException(503, '地図がまだ届いていません')
    return bridge.map


@app.post('/api/patrol')
async def post_patrol():
    """巡回を始める。終わるのは待たない."""
    try:
        await bridge.start_patrol()
    except NotConnectedError:
        raise HTTPException(503, 'rosbridge につながっていません')
    except PatrolRunningError:
        raise HTTPException(409, 'もう巡回しています')
    return bridge.state()


@app.post('/api/stop')
async def post_stop():
    """緊急停止。巡回中でなくても使える."""
    try:
        return {'canceled': await bridge.stop()}
    except NotConnectedError:
        raise HTTPException(503, 'rosbridge につながっていません')


@app.websocket('/ws')
async def send_state(websocket: WebSocket):
    """状態を 0.2 秒ごとに送り続ける."""
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(bridge.state())
            await asyncio.sleep(STATE_INTERVAL_SEC)
    except WebSocketDisconnect:
        pass
