[CmdletBinding()]
param([ValidateSet('all','android','arm')][string]$Target='all')
$ErrorActionPreference='Stop'
$root = Split-Path $PSScriptRoot -Parent
$Sdk = if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { Join-Path $env:USERPROFILE 'android-sdk' }
Push-Location -LiteralPath $root
try {
    if ($Target -in 'all','arm') {
        $bin = $env:RX1_LLVM_BIN
        if (-not $bin) {
            $ndk = Get-ChildItem -LiteralPath (Join-Path $Sdk 'ndk') -Directory -ErrorAction SilentlyContinue |
                Sort-Object Name -Descending | Select-Object -First 1
            if ($ndk) { $bin = Join-Path $ndk.FullName 'toolchains\llvm\prebuilt\windows-x86_64\bin' }
        }
        if (-not $bin -or !(Test-Path -LiteralPath (Join-Path $bin 'clang.exe'))) {
            throw 'Set RX1_LLVM_BIN to the directory containing clang.exe. See docs/build.en.md.'
        }
        New-Item -ItemType Directory -Force -Path 'dist\arm' | Out-Null
        foreach ($name in 'rx1_iso','rx1_status','rx1_view') {
            & (Join-Path $bin 'clang.exe') --target=arm-none-eabi -march=armv6 -mthumb -mfloat-abi=soft -Os -std=c11 -Wall -Wextra -Werror -ffreestanding -fno-strict-aliasing -fno-unwind-tables -fno-stack-protector -c "wheel\native\$name.c" -o "dist\arm\$name.o"
            if ($LASTEXITCODE) { throw "ARM compile failed for $name" }
        }
        Write-Output 'ARM objects ready in dist\arm'
    }
    if ($Target -in 'all','android') {
        & .\android\build-local.ps1 -Sdk $Sdk
        & .\android\test-local.ps1 -Sdk $Sdk
        New-Item -ItemType Directory -Force -Path 'dist\android' | Out-Null
        Copy-Item -LiteralPath 'android\build\RX1-Photo-Info-0.04.04.apk' -Destination 'dist\android\'
        Write-Output 'Android APK ready in dist\android'
    }
} finally {
    Pop-Location
}
