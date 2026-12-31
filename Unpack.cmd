@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "source=%~1"
pushd "%~dp0" || exit /b 1
set "python=build\python-3.13.12\python.exe"
if exist "%python%" goto run
set "python=python"
python -B -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto run
echo Run Build.cmd first or install Python 3.10+ / 请先运行 Build.cmd 或安装 Python 3.10+
set "rc=1"
goto end
:run
"%python%" -B -X utf8 tools\unpack.py "%source%"
set "rc=%errorlevel%"
:end
popd
if not defined RX1_UNATTENDED pause
exit /b %rc%
