@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\.deps;%CD%\src"
set /p "runtime="<"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\selected-framework"
"%runtime%\dependencies\python\python.exe" -m triz_dss.main
if errorlevel 1 pause
