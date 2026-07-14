# 手机输入 → 电脑

同一 WiFi 下，手机浏览器把文字/图片发到 Windows 电脑：文字自动粘贴到当前光标处，图片保存并写入剪贴板。

## 界面预览

| 电脑端 | 手机端 |
|:---:|:---:|
| ![电脑端：扫码连接与历史](docs/screenshots/desktop.png) | ![手机端：发送文字与图片](docs/screenshots/mobile.png) |

## 环境

- Windows 10/11
- Python 3.10+

## 安装

```bash
cd 手机输入
D:\Python\anacobda\python.exe -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

（也可换成你本机可用的 Python 3.9+）

## 启动

```bash
python main.py
```

关闭窗口或点「后台运行」会缩到系统托盘，服务继续；右键托盘图标可「显示窗口」或「退出程序」。

## 用法

1. **发文字**：手机写好后点「发送文字」。发送前先在电脑上点一下目标输入框。
2. **发图片**：选择图片后点「发送图片」。电脑会保存到 `%LOCALAPPDATA%\PhoneInput\received\`，并自动粘贴到当前焦点窗口（发送前请先点一下目标输入框）。
3. 电脑窗口可查看发送历史与最近图片预览。

## 防火墙

若手机打不开页面，请在 Windows 防火墙中允许 Python / 端口 `8765` 的入站连接。

## 打包 exe

```bash
build_exe.bat
```

生成文件：`dist\PhoneInput.exe`（单文件、无控制台窗口）。图片保存在 `%LOCALAPPDATA%\PhoneInput\received\`，不会在 exe 旁或桌面生成 `received` 文件夹。

## 测试

```bash
pytest -q
```
