@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
set "rc=1"
set "python=.venv\Scripts\python.exe"
if exist "%python%" if exist "deps\Sony-PMCA-RE\pmca\usb\sony.py" goto run
set "python=dist\RX1\runtime\python.exe"
if exist "%python%" goto run
echo 请先双击 Build.cmd 准备运行环境 / Run Build.cmd first.
goto end
:run
if /i "%~1"=="--check" goto check
if not "%~1"=="" (
    echo 已有镜像请拖到 Unpack.cmd / Drop existing backups onto Unpack.cmd.
    goto end
)
"%python%" -B -X utf8 tools\backup_rx1.py
set "rc=%errorlevel%"
goto end
:check
"%python%" -B -X utf8 tools\backup_rx1.py --check
set "rc=%errorlevel%"
:end
popd
if not defined RX1_UNATTENDED pause
exit /b %rc%
