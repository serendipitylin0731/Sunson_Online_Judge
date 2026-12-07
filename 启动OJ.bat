@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
title 星火 OJ - Python 在线评测（局域网）
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

set "PYEXE="
set "PYARGS="
for %%P in (
  "%~dp0.venv\Scripts\python.exe"
  "D:\05_envs\anaconda3\python.exe"
  "D:\05_envs\python3.12\python.exe"
  "%USERPROFILE%\anaconda3\python.exe"
  "%ProgramData%\anaconda3\python.exe"
  "%LOCALAPPDATA%\anaconda3\python.exe"
) do if not defined PYEXE if exist "%%~P" call :check_python "%%~P"
if not defined PYEXE for /f "delims=" %%P in ('where python.exe 2^>nul') do (
  if not defined PYEXE call :check_python "%%P"
)
if not defined PYEXE for /f "delims=" %%P in ('where py.exe 2^>nul') do (
  if not defined PYEXE call :check_python "%%P" -3
)
if not defined PYEXE (
  echo [错误] 没有找到可用的 Python 3.8 或更新版本。请安装 Python 或在项目目录创建 .venv。
  set "RESULT=1"
  goto :finish
)

echo 使用解释器："%PYEXE%" %PYARGS%
if /i "%~1"=="--lan" goto :lan
if /i "%~1"=="--check-problem" goto :check_problem
"%PYEXE%" %PYARGS% -c "from tools.lan_setup import port_busy; raise SystemExit(3 if port_busy(8000) else 0)"
if errorlevel 1 (
  set "RESULT=%ERRORLEVEL%"
  if errorlevel 3 echo [提示] 8000 端口已被占用，请查看现有服务，或使用一键配置局域网.bat --port 8080。
  goto :finish
)
"%PYEXE%" %PYARGS% app.py 8000 --open
set "RESULT=%ERRORLEVEL%"
if "%RESULT%"=="0" echo 服务已停止。
goto :finish

:lan
title 星火 OJ - 局域网配置
"%PYEXE%" %PYARGS% tools\lan_setup.py %*
set "RESULT=%ERRORLEVEL%"
goto :finish

:check_problem
"%PYEXE%" %PYARGS% -m tools.problem_check
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" goto :finish
popd
exit /b 0

:finish
if not "%RESULT%"=="0" echo 操作结束，退出码 %RESULT%。请查看上方提示。
popd
pause
exit /b %RESULT%

:check_python
rem 跳过 Microsoft Store 的应用执行别名和预发行解释器。
set "CANDIDATE=%~1"
if /i not "%CANDIDATE:\Microsoft\WindowsApps\=%"=="%CANDIDATE%" exit /b 1
"%CANDIDATE%" %~2 -c "import sys, sqlite3; sys.exit(not (sys.version_info >= (3, 8) and sys.version_info.releaselevel == 'final' and sqlite3.connect(':memory:').execute('SELECT value FROM json_each(?)', ('[1]',)).fetchone() == (1,)))" >nul 2>&1
if errorlevel 1 exit /b 1
set "PYEXE=%CANDIDATE%"
set "PYARGS=%~2"
exit /b 0
