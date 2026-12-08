@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
rem 例如：setup-lan.bat --port 8080
call "%~dp0start.bat" --lan %*
exit /b %ERRORLEVEL%
