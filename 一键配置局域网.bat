@echo off
chcp 65001 >nul
title 星火 OJ - 局域网一键配置
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

rem ============================================================
rem  到机房插上网线后双击本文件：
rem    1) 自动申请管理员权限（配置防火墙需要）
rem    2) 检查网络、端口、防火墙、网络位置
rem    3) 添加 8000 端口入站放行规则
rem    4) 写一份「局域网访问说明.txt」并问你要不要启动 OJ
rem  想换端口：给本文件建个快捷方式，目标后面加 --port 8080
rem ============================================================

if "%OJ_NO_ELEVATE%"=="1" goto :main

net session >nul 2>&1
if errorlevel 1 (
  echo.
  echo 正在申请管理员权限（配置防火墙需要，请在弹出的窗口点「是」）...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%~f0' -ArgumentList '--elevated' -Verb RunAs"
  exit /b
)

:main

rem ---- 选择解释器（与 启动OJ.bat 保持一致）----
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
echo.
"%PYEXE%" tools\lan_setup.py --apply --save %*
if errorlevel 3 (
  echo.
  echo [提示] 端口被别的程序占用了，OJ 起不来。
  echo        先关掉占用端口的程序，或者用 --port 8080 换个端口重跑。
  echo.
  pause
  exit /b 1
)
if errorlevel 2 (
  echo.
  echo [提示] 没有检测到可用的局域网地址，先按上面的提示检查网络。
  echo.
  pause
  exit /b 1
)

echo.
choice /c YN /n /m "现在启动 OJ 服务吗？(Y=启动 / N=只做配置) "
if errorlevel 2 goto :done

echo.
echo 正在启动 OJ，关闭这个窗口即停止服务...
echo.
"%PYEXE%" app.py 8000 --open

:done
echo.
echo 配置完成。学生访问地址见上面的 http:// 一行，也保存在「局域网访问说明.txt」。
pause
