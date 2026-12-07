@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
rem 例如：一键配置局域网.bat --port 8080
call "%~dp0启动OJ.bat" --lan %*
exit /b %ERRORLEVEL%
