# Standalone debug APK builder. Uses local Android SDK tools only.
[CmdletBinding()]
param(
    [string]$Sdk = $(if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { Join-Path $env:USERPROFILE 'android-sdk' })
)
$ErrorActionPreference = 'Stop'
function Invoke-Rx1BuildTool {
    param([string]$Tool, [string[]]$Parameters)
    & $Tool @Parameters
    if ($LASTEXITCODE -ne 0) { throw "$Tool failed ($LASTEXITCODE)" }
}

$tools = Join-Path $Sdk 'build-tools\34.0.0'
$android = Join-Path $Sdk 'platforms\android-34\android.jar'
$debug = Join-Path $env:USERPROFILE '.android\debug.keystore'
if (-not (Test-Path -LiteralPath $debug)) { throw "The standard Android debug keystore is required" }
Push-Location -LiteralPath $PSScriptRoot
try {
$src = 'app\src\main'
$build = 'build'
$work = Join-Path $build ('local-' + (Get-Date -Format yyyyMMdd-HHmmss-fff))
$classes = Join-Path $work 'compiled'
$gen = Join-Path $work 'gen'
$dex = Join-Path $work 'dex'
foreach ($dir in @($work,$classes,$gen,$dex)) {
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
}
$compiler = Get-Command javac.exe -All | Where-Object { $_.Source -match 'jdk-?17' } | Select-Object -First 1
if (-not $compiler) { $compiler = Get-Command javac.exe }
$env:JAVA_HOME = Split-Path (Split-Path $compiler.Source -Parent) -Parent
$manifest = Get-Content -LiteralPath (Join-Path $src 'AndroidManifest.xml') -Raw -Encoding UTF8
$manifest = $manifest.Replace('<manifest ', '<manifest package="local.rx1.photoinfo" ')
$xml = Join-Path $work 'AndroidManifest.xml'
[IO.File]::WriteAllText((Join-Path $PSScriptRoot $xml),$manifest,[Text.UTF8Encoding]::new($false))
$res = Join-Path $work 'resources.zip'
$raw = Join-Path $work 'raw.apk'
$jar = Join-Path $work 'program.jar'
$aligned = Join-Path $work 'aligned.apk'
$apk = Join-Path $build 'RX1-Photo-Info-0.04.04.apk'
$aapt = Join-Path $tools 'aapt2.exe'
Invoke-Rx1BuildTool $aapt @('compile','--dir',(Join-Path $src 'res'),'-o',$res)
Invoke-Rx1BuildTool $aapt @('link','-I',$android,'--manifest',$xml,'--min-sdk-version','23','--target-sdk-version','34','--version-code','404','--version-name','0.04.04','--java',$gen,'-o',$raw,$res)
$code = @(Get-ChildItem -LiteralPath @((Join-Path $src 'java'),$gen) -Filter '*.java' -File -Recurse | ForEach-Object { $_.FullName })
Invoke-Rx1BuildTool $compiler.Source (@('--release','8','-g','-encoding','UTF-8','-classpath',$android,'-d',$classes) + $code)
Invoke-Rx1BuildTool jar.exe @('cf',$jar,'-C',$classes,'.')
Invoke-Rx1BuildTool (Join-Path $tools 'd8.bat') @('--debug','--lib',$android,'--min-api','23','--output',$dex,$jar)
Invoke-Rx1BuildTool jar.exe @('uf',$raw,'-C',$dex,'classes.dex')
Invoke-Rx1BuildTool (Join-Path $tools 'zipalign.exe') @('4',$raw,$aligned)
Invoke-Rx1BuildTool (Join-Path $tools 'apksigner.bat') @('sign','--ks',$debug,'--ks-key-alias','androiddebugkey','--ks-pass','pass:android','--key-pass','pass:android','--v4-signing-enabled','false','--out',$apk,$aligned)
Invoke-Rx1BuildTool (Join-Path $tools 'aapt.exe') @('dump','permissions',$apk)
Write-Output "APK created at $(Join-Path $PSScriptRoot $apk)"
} finally {
    Pop-Location
}
