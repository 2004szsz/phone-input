from __future__ import annotations

import threading
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import messagebox
from typing import Optional

import customtkinter as ctk
import qrcode
from PIL import Image, ImageDraw

from app.config import PORT
from app.server import get_lan_ips
from app.storage import HistoryItem, Storage


def _make_tray_icon() -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((4, 4, 60, 60), radius=12, fill=(15, 107, 92, 255))
    draw.rounded_rectangle((18, 14, 46, 50), radius=4, fill=(255, 252, 247, 255))
    return img


class AppGUI(ctk.CTk):
    def __init__(
        self,
        port: int = PORT,
        on_close: Optional[Callable[[], None]] = None,
        storage: Optional[Storage] = None,
    ) -> None:
        super().__init__()
        self.port = port
        self._on_close = on_close
        self._storage = storage
        self._ips = get_lan_ips()
        self._qr_image = None
        self._preview_image = None
        self._tray = None
        self._tray_thread = None
        self._exiting = False

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.title("手机输入 → 电脑")
        self.geometry("540x820")
        self.minsize(420, 680)

        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        header = ctk.CTkLabel(self, text="手机输入到电脑", font=ctk.CTkFont(size=22, weight="bold"))
        header.pack(padx=16, pady=(16, 8), anchor="w")

        tip = ctk.CTkLabel(
            self,
            text="手机连同一 WiFi，扫下方二维码。发送前先点电脑输入框。点「后台运行」或关窗口可缩到托盘。",
            wraplength=500,
            justify="left",
        )
        tip.pack(padx=16, pady=(0, 8), anchor="w")

        addr_frame = ctk.CTkFrame(self)
        addr_frame.pack(fill="x", padx=16, pady=8)

        ctk.CTkLabel(addr_frame, text="访问地址").pack(anchor="w", padx=12, pady=(10, 0))
        self.ip_var = tk.StringVar(value=self._ips[0] if self._ips else "127.0.0.1")
        self.ip_menu = ctk.CTkOptionMenu(
            addr_frame,
            values=self._ips or ["127.0.0.1"],
            variable=self.ip_var,
            command=self._refresh_url,
        )
        self.ip_menu.pack(fill="x", padx=12, pady=6)

        self.url_label = ctk.CTkLabel(addr_frame, text="", font=ctk.CTkFont(size=16, weight="bold"))
        self.url_label.pack(anchor="w", padx=12, pady=(0, 4))

        ctk.CTkLabel(addr_frame, text="手机扫码连接").pack(anchor="w", padx=12, pady=(4, 0))
        self.qr_label = ctk.CTkLabel(addr_frame, text="")
        self.qr_label.pack(padx=12, pady=(6, 12), anchor="center")

        self._refresh_url()

        action_row = ctk.CTkFrame(self, fg_color="transparent")
        action_row.pack(fill="x", padx=16, pady=(0, 8))
        self.bg_btn = ctk.CTkButton(action_row, text="后台运行（最小化到托盘）", command=self.hide_to_tray)
        self.bg_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.quit_btn = ctk.CTkButton(
            action_row,
            text="退出程序",
            fg_color="#5c574e",
            hover_color="#3f3b35",
            command=self.quit_app,
            width=100,
        )
        self.quit_btn.pack(side="right")

        self.status_label = ctk.CTkLabel(self, text="服务已启动 · 连接数: 0")
        self.status_label.pack(padx=16, pady=4, anchor="w")

        self.notice_label = ctk.CTkLabel(self, text="", text_color="#c45c26")
        self.notice_label.pack(padx=16, pady=2, anchor="w")

        history_head = ctk.CTkFrame(self, fg_color="transparent")
        history_head.pack(fill="x", padx=16, pady=(12, 4))
        ctk.CTkLabel(history_head, text="历史").pack(side="left")
        self.clear_btn = ctk.CTkButton(
            history_head,
            text="清空",
            width=72,
            height=28,
            fg_color="#a33b2b",
            hover_color="#7f2d22",
            command=self.clear_history_and_data,
        )
        self.clear_btn.pack(side="right")

        self.history_box = ctk.CTkTextbox(self, height=160)
        self.history_box.pack(fill="both", expand=True, padx=16, pady=4)
        self.history_box.configure(state="disabled")

        ctk.CTkLabel(self, text="最近图片预览").pack(padx=16, pady=(8, 4), anchor="w")
        self.preview_label = ctk.CTkLabel(self, text="暂无图片")
        self.preview_label.pack(padx=16, pady=(0, 16), anchor="w")

    def current_url(self) -> str:
        return f"http://{self.ip_var.get()}:{self.port}"

    def _refresh_url(self, _value: Optional[str] = None) -> None:
        url = self.current_url()
        self.url_label.configure(text=url)
        self._update_qr(url)

    def _update_qr(self, url: str) -> None:
        try:
            qr = qrcode.QRCode(version=1, box_size=6, border=2)
            qr.add_data(url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
            size = (200, 200)
            img = img.resize(size)
            self._qr_image = ctk.CTkImage(light_image=img, dark_image=img, size=size)
            self.qr_label.configure(image=self._qr_image, text="")
        except Exception as exc:  # noqa: BLE001
            self.qr_label.configure(image=None, text=f"二维码生成失败: {exc}")

    def set_client_count(self, count: int) -> None:
        self.after(0, lambda: self.status_label.configure(text=f"服务已启动 · 连接数: {count}"))

    def show_notice(self, text: str) -> None:
        self.after(0, lambda: self.notice_label.configure(text=text))

    def append_history(self, item: HistoryItem, notice: Optional[str] = None) -> None:
        def _apply() -> None:
            stamp = item.timestamp.strftime("%H:%M:%S")
            if item.kind == "text":
                line = f"[{stamp}] 文字: {item.content}\n"
            else:
                path = str(item.path) if item.path else item.content
                line = f"[{stamp}] 图片: {path}\n"
            self.history_box.configure(state="normal")
            self.history_box.insert("end", line)
            self.history_box.see("end")
            self.history_box.configure(state="disabled")
            if notice:
                self.notice_label.configure(text=notice)
            if item.kind == "image" and item.path:
                self._show_preview(item.path)

        self.after(0, _apply)

    def _show_preview(self, path: Path) -> None:
        try:
            img = Image.open(path)
            img.thumbnail((240, 180))
            self._preview_image = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
            self.preview_label.configure(image=self._preview_image, text="")
        except Exception as exc:  # noqa: BLE001
            self.preview_label.configure(image=None, text=f"预览失败: {exc}")

    def clear_history_and_data(self) -> None:
        if self._storage is None:
            self.show_notice("无法清空：存储未初始化")
            return
        ok = messagebox.askyesno(
            "清空确认",
            "将清空历史记录，并删除本地已保存的图片数据。\n确定继续？",
            parent=self,
        )
        if not ok:
            return
        result = self._storage.clear_all()
        self.history_box.configure(state="normal")
        self.history_box.delete("1.0", "end")
        self.history_box.configure(state="disabled")
        self._preview_image = None
        self.preview_label.configure(image=None, text="暂无图片")
        deleted = result.get("deleted_files", 0)
        errors = result.get("errors", 0)
        if errors:
            self.show_notice(f"已清空历史；删除 {deleted} 个文件，{errors} 个失败")
        else:
            self.show_notice(f"已清空历史与本地数据（删除 {deleted} 个文件）")

    def _ensure_tray(self) -> None:
        if self._tray is not None:
            return
        try:
            import pystray
        except ImportError:
            self.show_notice("未安装 pystray，无法托盘后台运行")
            return

        menu = pystray.Menu(
            pystray.MenuItem("显示窗口", self._tray_show, default=True),
            pystray.MenuItem("退出程序", self._tray_quit),
        )
        self._tray = pystray.Icon(
            "PhoneInput",
            _make_tray_icon(),
            "手机输入（后台运行中）",
            menu,
        )
        self._tray_thread = threading.Thread(target=self._tray.run, daemon=True)
        self._tray_thread.start()

    def hide_to_tray(self) -> None:
        if self._exiting:
            return
        self._ensure_tray()
        if self._tray is None:
            return
        self.withdraw()
        self.show_notice("已在托盘后台运行，双击托盘图标可恢复")

    def show_from_tray(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()

    def _tray_show(self, _icon=None, _item=None) -> None:
        self.after(0, self.show_from_tray)

    def _tray_quit(self, _icon=None, _item=None) -> None:
        self.after(0, self.quit_app)

    def quit_app(self) -> None:
        if self._exiting:
            return
        self._exiting = True
        if self._tray is not None:
            try:
                self._tray.stop()
            except Exception:
                pass
            self._tray = None
        if self._on_close:
            self._on_close()
        self.destroy()


def run_gui(gui: AppGUI) -> None:
    gui.mainloop()


def schedule(gui: AppGUI, fn: Callable[[], None]) -> None:
    if threading.current_thread() is threading.main_thread():
        fn()
    else:
        gui.after(0, fn)
