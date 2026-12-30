@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
set "rc=1"
set "py=build\python-3.13.12"
set "pkg=build\cache\python-3.13.12-embed-amd64.zip"
echo [1/5] Preparing Windows x64 tools / 准备构建环境
if not exist "build\cache" mkdir "build\cache"
if not exist "%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" (
    echo Install Windows .NET Framework 4.8 x64 and retry.
    goto end
)
if exist "%pkg%" goto unpack
"%SystemRoot%\System32\curl.exe" -fsSL --retry 2 --connect-timeout 20 --max-time 240 --proto "=https" --proto-redir "=https" -o "%pkg%.part" "https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip"
if errorlevel 1 goto end
ren "%pkg%.part" "python-3.13.12-embed-amd64.zip" || goto end
:unpack
if not exist "%py%" mkdir "%py%"
"%SystemRoot%\System32\tar.exe" -xf "%pkg%" -C "%py%"
if errorlevel 1 goto end
"%py%\python.exe" -B -X utf8 tools\build.py
if errorlevel 1 goto end
if /i "%~1"=="--all" (
    powershell.exe -NoProfile -File tools\build-extras.ps1 -Target all
    if errorlevel 1 goto end
)
set "rc=0"
:end
if not "%rc%"=="0" echo Build stopped. See docs\build.en.md / 构建中止，请查看 docs\build.md
popd
if "%~1"=="" pause
exit /b %rc%
