@echo off
setlocal
cd /d "%~dp0"
set "ENDOHELPER_CLASSIC=1"
start "" "%~dp0EndoHelper.exe"
