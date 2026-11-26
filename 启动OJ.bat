@echo off
chcp 65001 >nul
title 星火 OJ - Python 在线评测（局域网）
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

rem ---- 选择解释器 ----
rem 1) 项目自带 .venv（如果以后给项目单独建环境）
rem 2) Anaconda 常见位置（本机教学环境，库最全）
rem 3) PATH 里的 python
rem 说明：上级工作区的 .venv 是 Python 3.12.0a7 预览版，第三方 C 扩展加载不了，
rem       故意不放进候选列表；要用别的解释器请在后台「站点设置 → 评测解释器」里指定。
set "PYEXE="
for %%P in (
  "%~dp0.venv\Scripts\python.exe"
  "D:\05_envs\anaconda3\python.exe"
  "D:\05_envs\python3.12\python.exe"
  "%USERPROFILE%\anaconda3\python.exe"
  "%USERPROFILE%\Anaconda3\python.exe"
  "%ProgramData%\anaconda3\python.exe"
  "%ProgramData%\Anaconda3\python.exe"
  "%LOCALAPPDATA%\anaconda3\python.exe"
) do (
  if not defined PYEXE if exist %%P set "PYEXE=%%P"
)
if not defined PYEXE (
  where python >nul 2>nul && set "PYEXE=python"
)
if not defined PYEXE (
  echo.
  echo [ERROR] 没有找到 Python，请先安装 Python 3.8+ 或 Anaconda。
  echo.
  pause
  exit /b 1
)

echo 使用解释器: %PYEXE%
"%PYEXE%" app.py 8000 --open
echo.
echo 服务已停止。
pause
