@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Virtual env not found. Create it first.
  exit /b 1
)

.venv\Scripts\python.exe -m pip install -q pyinstaller
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean PhoneInput.spec

echo.
echo Done: dist\PhoneInput.exe
echo Run that exe; phone opens the URL shown in the window.
endlocal
