# Fetch the two public source dependencies. No driver installation or camera access.
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    foreach ($repo in 'huchenz1/sony-rx1-ram-unlock', 'ma1co/Sony-PMCA-RE') {
        $dir = Join-Path 'deps' ($repo.Split('/')[1])
        if (-not (Test-Path -LiteralPath $dir)) {
            git clone --quiet --depth 1 "https://github.com/$repo.git" $dir
            if ($LASTEXITCODE) { throw "Download failed for $repo" }
        }
    }
    if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
        python -m venv .venv
        if ($LASTEXITCODE) { throw 'Python virtual environment failed' }
    }
    & .\.venv\Scripts\python.exe -m pip install 'pyusb>=1.2.1,<2' 'pycryptodomex>=3.20,<4'
    if ($LASTEXITCODE) { throw 'Python dependency installation failed' }
    & .\.venv\Scripts\python.exe -B rx1.py check
    if ($LASTEXITCODE) { throw 'Dependency check failed' }
} finally {
    Pop-Location
}
