@echo off
chcp 65001 >nul
title 星火 OJ - Python 在线评测（局域网）
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

rem ---- 选择解释器：优先 Anaconda（库最全），其次 PATH 里的 python ----
set "PYEXE="
for %%P in (
  "D:\05_envs\anaconda3\python.exe"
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
