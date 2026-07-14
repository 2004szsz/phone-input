from __future__ import annotations

import base64
import json
import socket
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional, Protocol

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import MAX_IMAGE_BYTES, WEB_DIR
from app.storage import HistoryItem, Storage


class SupportsInject(Protocol):
    def paste_text(self, content: str) -> None: ...
    def paste_image(self, path: Path) -> None: ...


OnHistory = Callable[[HistoryItem, Optional[str]], None]
OnClients = Callable[[int], None]


def get_lan_ips():
    # type: () -> list
    ips = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except OSError:
        pass

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip not in ips and not ip.startswith("127."):
                ips.insert(0, ip)
    except OSError:
        pass

    return ips or ["127.0.0.1"]


class ConnectionManager:
    def __init__(self) -> None:
        self.active: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active:
            self.active.remove(websocket)

    @property
    def count(self) -> int:
        return len(self.active)


def create_app(
    storage: Storage,
    injector: SupportsInject,
    on_history: Optional[OnHistory] = None,
    on_clients: Optional[OnClients] = None,
) -> FastAPI:
    app = FastAPI(title="Phone Input")
    manager = ConnectionManager()
    web_dir = Path(WEB_DIR)

    def notify_clients() -> None:
        if on_clients:
            on_clients(manager.count)

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(web_dir / "index.html")

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await manager.connect(websocket)
        notify_clients()
        try:
            while True:
                raw = await websocket.receive_text()
                try:
                    message = json.loads(raw)
                except json.JSONDecodeError:
                    await websocket.send_text(json.dumps({"type": "error", "message": "无效 JSON"}))
                    continue

                reply = handle_message(message, storage, injector, on_history)
                await websocket.send_text(json.dumps(reply, ensure_ascii=False))
        except WebSocketDisconnect:
            pass
        finally:
            manager.disconnect(websocket)
            notify_clients()

    if web_dir.exists():
        app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")

    app.state.manager = manager
    return app


def handle_message(
    message: dict[str, Any],
    storage: Storage,
    injector: SupportsInject,
    on_history: Optional[OnHistory] = None,
) -> dict[str, Any]:
    msg_type = message.get("type")

    if msg_type == "ping":
        return {"type": "pong"}

    if msg_type == "text":
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            return {"type": "error", "message": "文字不能为空"}
        item = storage.add_text(content)
        notice = None
        try:
            injector.paste_text(content)
        except Exception as exc:  # noqa: BLE001
            notice = f"已复制到剪贴板，请手动粘贴（{exc}）"
        if on_history:
            on_history(item, notice)
        return {"type": "ok", "notice": notice}

    if msg_type == "image":
        name = message.get("name") or "image.jpg"
        data_b64 = message.get("data")
        if not isinstance(data_b64, str) or not data_b64:
            return {"type": "error", "message": "缺少图片数据"}
        try:
            raw = base64.b64decode(data_b64, validate=False)
        except Exception:
            return {"type": "error", "message": "图片解码失败"}
        if len(raw) > MAX_IMAGE_BYTES:
            return {"type": "error", "message": "图片超过 2MB 限制"}
        item = storage.save_image(raw, str(name))
        notice = None
        try:
            assert item.path is not None
            injector.paste_image(item.path)
        except Exception as exc:  # noqa: BLE001
            notice = f"图片已保存；自动粘贴失败，请手动 Ctrl+V（{exc}）"
        if on_history:
            on_history(item, notice)
        return {"type": "ok", "notice": notice, "path": str(item.path)}

    return {"type": "error", "message": f"未知类型: {msg_type}"}
