from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Literal, Optional

from app.config import HISTORY_LIMIT, RECEIVED_DIR


@dataclass
class HistoryItem:
    kind: Literal["text", "image"]
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    path: Optional[Path] = None


class Storage:
    def __init__(self, received_dir: Optional[Path] = None, history_limit: int = HISTORY_LIMIT) -> None:
        self.received_dir = Path(received_dir or RECEIVED_DIR)
        self.history_limit = history_limit
        self._history: List[HistoryItem] = []
        self._lock = threading.Lock()

    def add_text(self, content: str) -> HistoryItem:
        item = HistoryItem(kind="text", content=content)
        with self._lock:
            self._history.append(item)
            self._trim()
        return item

    def save_image(self, data: bytes, name: str) -> HistoryItem:
        self.received_dir.mkdir(parents=True, exist_ok=True)
        safe = self._safe_name(name)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = self.received_dir / f"{stamp}_{safe}"
        path.write_bytes(data)
        item = HistoryItem(kind="image", content=safe, path=path)
        with self._lock:
            self._history.append(item)
            self._trim()
        return item

    def list_history(self) -> List[HistoryItem]:
        with self._lock:
            return list(self._history)

    def clear_all(self) -> dict:
        """Clear in-memory history and delete local received files."""
        with self._lock:
            self._history.clear()

        deleted = 0
        errors = 0
        if not self.received_dir.exists():
            return {"deleted_files": 0, "errors": 0}
        for path in self.received_dir.iterdir():
            if not path.is_file():
                continue
            if path.name == ".gitkeep":
                continue
            try:
                path.unlink()
                deleted += 1
            except OSError:
                errors += 1
        return {"deleted_files": deleted, "errors": errors}

    def _trim(self) -> None:
        overflow = len(self._history) - self.history_limit
        if overflow > 0:
            del self._history[:overflow]

    @staticmethod
    def _safe_name(name: str) -> str:
        base = Path(name or "image.bin").name
        cleaned = re.sub(r"[^\w.\u4e00-\u9fff-]+", "_", base, flags=re.UNICODE)
        return cleaned[:120] or "image.bin"
