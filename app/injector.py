from __future__ import annotations

import io
import time
from pathlib import Path

import pyperclip


class Injector:
    def __init__(self) -> None:
        self._keyboard = None

    def _get_keyboard(self):
        if self._keyboard is None:
            from pynput.keyboard import Controller

            self._keyboard = Controller()
        return self._keyboard

    def _press_ctrl_v(self) -> None:
        from pynput.keyboard import Key

        time.sleep(0.08)
        keyboard = self._get_keyboard()
        with keyboard.pressed(Key.ctrl):
            keyboard.press("v")
            keyboard.release("v")
        time.sleep(0.05)

    def paste_text(self, content: str) -> None:
        pyperclip.copy(content)
        self._press_ctrl_v()

    def paste_image(self, path: Path) -> None:
        """Put image on clipboard then simulate Ctrl+V into the focused window."""
        self._set_clipboard_image(path)
        self._press_ctrl_v()

    # Backward-compatible alias used by older call sites / tests
    def copy_image(self, path: Path) -> None:
        self.paste_image(path)

    def _set_clipboard_image(self, path: Path) -> None:
        try:
            import win32clipboard
            import win32con
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("图片剪贴板需要 Windows 与 pywin32") from exc

        from PIL import Image

        image = Image.open(path)
        if image.mode != "RGB":
            image = image.convert("RGB")

        with io.BytesIO() as output:
            image.save(output, "BMP")
            data = output.getvalue()[14:]

        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32con.CF_DIB, data)
        finally:
            win32clipboard.CloseClipboard()
