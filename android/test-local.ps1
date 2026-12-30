[CmdletBinding()]
param([string]$Sdk = $(if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { Join-Path $env:USERPROFILE 'android-sdk' }))
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $jdk = (Get-Command javac.exe -All | Where-Object { $_.Source -match 'jdk-?17' } | Select-Object -First 1).Source
    if (-not $jdk) { $jdk = (Get-Command javac.exe).Source }
    $bin = Split-Path $jdk -Parent
    $env:JAVA_HOME=Split-Path $bin -Parent
    $out = Join-Path 'build' ('tests-' + (Get-Date -Format yyyyMMdd-HHmmss-fff))
    New-Item -ItemType Directory -Path $out -Force | Out-Null
    $src = 'app/src/main/java/local/rx1/photoinfo'
    $tests = @(Get-ChildItem -LiteralPath 'tests' -Filter '*.java' -Recurse -File | ForEach-Object { $_.FullName })
    & $jdk --release 8 -encoding UTF-8 -d $out "$src/Survey.java" "$src/PhotoProperties.java" "$src/StandardPhotoCheck.java" @tests
    if ($LASTEXITCODE) { throw 'Test compilation failed' }
    & (Join-Path $bin 'java.exe') -cp $out local.rx1.photoinfo.ReaderTest
    if ($LASTEXITCODE) { throw 'JVM check failed' }
    $tools = Join-Path $Sdk 'build-tools/34.0.0'
    $apk = 'build/RX1-Photo-Info-0.04.04.apk'
    $aapt = Join-Path $tools 'aapt.exe'
    $p = @(& $aapt dump permissions $apk)
    if ($LASTEXITCODE -or $p.Count -ne 1 -or $p[0] -ne 'package: local.rx1.photoinfo') {throw 'Unexpected Android manifest permissions'}
    $info = (& $aapt dump badging $apk) -join [Environment]::NewLine
    if ($LASTEXITCODE -or $info -notmatch "versionName='0\.04\.04'" -or $info -notmatch "versionCode='404'" -or $info -notmatch "targetSdkVersion:'34'" -or
        $info -notmatch "sdkVersion:'23'" -or $info -notmatch "launchable-activity: name='local\.rx1\.photoinfo\.MainActivity'") { throw 'APK identity or SDK range' }
    $files = @(& $aapt list $apk)
    if ($LASTEXITCODE -or $files -notcontains 'classes.dex' -or ($files -match '^lib/|^assets/|^classes\d+\.dex')) { throw 'Unexpected payload' }
    $analyzer = Join-Path $Sdk 'cmdline-tools/latest/bin/apkanalyzer.bat'
    $api = @(& $analyzer dex packages $apk)
    if ($LASTEXITCODE -or !($api -match '^C d .*local\.rx1\.photoinfo\.CameraReader$') -or
        ($api -match '^C d .*android\.(hardware|mtp)\.|^C d .*ReaderTest')) {throw 'Unexpected dex classes'}
    $methods = @($api | Where-Object {$_ -match '^M r \d+\s+\d+\s+\d+\s+android\.(mtp|hardware\.usb)\.'} |
        ForEach-Object {
            # Constructors in apkanalyzer have no return type.
            if($_ -notmatch 'android\.(?:mtp|hardware\.usb)\.(\w+)\s+(?:\S+\s+)?(\S+?)\(') { throw 'Unparsed Android device method' }
            "$($Matches[1]).$($Matches[2])"
        } | Sort-Object -Unique)
    $expected=@('UsbManager.getDeviceList','UsbManager.hasPermission',
        'UsbManager.requestPermission','UsbManager.openDevice','UsbInterface.getInterfaceClass','UsbDevice.getDeviceClass',
        'UsbDevice.getDeviceId','UsbDevice.getDeviceName','UsbDevice.getInterface','UsbDevice.getInterfaceCount','UsbDevice.getProductName',
        'UsbDevice.getProductId','UsbDevice.getVendorId','UsbDeviceConnection.close',
        'UsbInterface.getInterfaceSubclass','UsbInterface.getInterfaceProtocol','UsbInterface.getEndpoint',
        'UsbInterface.getEndpointCount','UsbEndpoint.getDirection','UsbEndpoint.getType',
        'UsbDeviceConnection.claimInterface','UsbDeviceConnection.releaseInterface','UsbDeviceConnection.bulkTransfer')
    $diff = @(Compare-Object $expected $methods)
    if($diff.Count) { $diff | Format-Table; throw 'Unexpected USB or MTP method set' }
    $tree = (& $aapt dump xmltree $apk AndroidManifest.xml) -join [Environment]::NewLine
    if ($LASTEXITCODE -or $tree -notmatch 'activity-alias' -or $tree -notmatch 'android\.permission\.DUMP' -or $tree -notmatch '\.ReadOnce') {
        throw 'Missing restricted read entry point'
    }
    $filter = (& $aapt dump xmltree $apk res/xml/sony_photo.xml) -join [Environment]::NewLine
    if ($LASTEXITCODE -or $tree -notmatch 'USB_DEVICE_ATTACHED' -or $filter -notmatch 'vendor-id=.*0x54c' -or
            $filter -notmatch 'class=.*0x6' -or $filter -notmatch 'subclass=.*0x1' -or $filter -notmatch 'protocol=.*0x1') {
        throw 'Missing Sony still-image filter'
    }
    $check = Get-Content -LiteralPath "$src/StandardPhotoCheck.java" -Raw -Encoding utf8
    if ($check -notmatch 'INFO\(0x1001\), START\(0x1002\), DESCRIPTION\(0x1014\), END\(0x1003\);' -or
            $check -match '(?i)0x1016|0x1017|controlTransfer' -or
            ([regex]::Matches($check, 'link\.send\(')).Count -ne 1) { throw 'Review permitted standard metadata operations' }
    if (!(Select-String -LiteralPath "$src/CameraReader.java" -Pattern 'claimInterface\(photo,false\)' -Quiet)) {
        throw 'Do not take over a busy USB interface'
    }
    Write-Output "PASS APK identity, no manifest permissions, application classes, $($methods.Count) declared Android USB/MTP method references."
} finally {
    Pop-Location
}
