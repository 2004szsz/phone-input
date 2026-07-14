# Phone-to-PC Input Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 手机通过局域网 WebSocket 向 Windows 电脑发送文字（自动粘贴到光标）与图片（落盘 + 剪贴板）。

**Architecture:** 单进程 Python：CustomTkinter GUI 主线程；FastAPI+WebSocket 在后台线程；文字/图片经剪贴板注入；静态手机页由同一服务托管。

**Tech Stack:** Python 3.10+、FastAPI、uvicorn、CustomTkinter、Pillow、pynput、pywin32、pyperclip

---

## File Structure

```
main.py
requirements.txt
.gitignore
app/config.py
app/storage.py
app/injector.py
app/server.py
app/gui.py
web/index.html
web/app.js
web/style.css
tests/test_storage.py
tests/test_protocol.py
received/
```

### Task 1: 项目骨架与依赖

**Files:**
- Create: `requirements.txt`, `.gitignore`, `app/__init__.py`, `app/config.py`

- [ ] **Step 1: 写入依赖与配置**

```txt
fastapi>=0.115.0
uvicorn[standard]>=0.32.0
customtkinter>=5.2.0
Pillow>=10.0.0
pynput>=1.7.7
pyperclip>=1.9.0
pywin32>=308
```

`app/config.py`: PORT=8765, RECEIVED_DIR 相对项目根, HOST=0.0.0.0, MAX_IMAGE_BYTES=2*1024*1024

- [ ] **Step 2: pip install -r requirements.txt**

### Task 2: storage 模块 + 测试

**Files:**
- Create: `app/storage.py`, `tests/test_storage.py`

- [ ] **Step 1: 测试** — `save_image(bytes, name) -> Path`；`add_text_history(content)`；历史列表有序
- [ ] **Step 2: 实现 storage**
- [ ] **Step 3: pytest 通过**

### Task 3: injector（文字 + 图片剪贴板）

**Files:**
- Create: `app/injector.py`

- [ ] **Step 1: `paste_text(content)`** — pyperclip.copy + pynput Ctrl+V
- [ ] **Step 2: `copy_image(path)`** — Pillow + win32clipboard CF_DIB（不自动粘贴）

### Task 4: WebSocket server + 手机前端

**Files:**
- Create: `app/server.py`, `web/index.html`, `web/app.js`, `web/style.css`

- [ ] **Step 1: FastAPI 静态挂载 `/`，WS `/ws`**
- [ ] **Step 2: 处理 text/image/ping；回调 on_text/on_image/on_clients**
- [ ] **Step 3: 手机页：连接状态、文本发送、图片压缩后 base64 发送、自动重连**

### Task 5: GUI + main 入口

**Files:**
- Create: `app/gui.py`, `main.py`

- [ ] **Step 1: GUI 显示 IP 列表、端口、连接数、历史列表、缩略图**
- [ ] **Step 2: main 启动后台 uvicorn + GUI mainloop**
- [ ] **Step 3: 手动验收文字注入与图片剪贴板**

### Task 6: README 使用说明

**Files:**
- Create: `README.md`

- [ ] 安装、启动、防火墙、用法
