$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    $python = Join-Path $PSScriptRoot 'runtime\python.exe'
}
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Missing Python runtime. Use the portable release or the prepared D:\air-maestro folder.'
}
$env:PYTHONUTF8 = '1'
Push-Location -LiteralPath $PSScriptRoot
try {
    & $python -B -m ma @args
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $code
