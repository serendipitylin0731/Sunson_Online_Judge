@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
call "%~dp0..\启动OJ.bat" --check-problem
exit /b %ERRORLEVEL%
