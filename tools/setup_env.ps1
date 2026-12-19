#requires -Version 5.1
<#
  一键重建 T0 环境（Windows / PowerShell）
  用法（在项目根目录执行）：
    powershell -ExecutionPolicy Bypass -File tools\setup_env.ps1
    powershell -ExecutionPolicy Bypass -File tools\setup_env.ps1 -Force   # 删掉 .venv 重装

  说明：
    - 模型 / SoundFont / DLL 都是大文件，本脚本不自动下载；缺失时会给出获取提示并停止。
    - 必须先准备 Python 3.12（py -3.12 可用），脚本不会替你改系统 Python 3.14。
    - 项目路径含非 ASCII 字符时直接拒绝（MediaPipe 原生层打不开中文路径）。
#>
param([switch]$Force)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $root ".venv"
$py = Join-Path $venv "Scripts\python.exe"

if ($root -match '[^\x00-\x7F]') {
    Write-Host "[FAIL] 项目路径包含非 ASCII 字符：$root"
    Write-Host "       MediaPipe 无法加载中文路径下的模型，请把项目放在 D:\air-maestro 后再运行。"
    exit 1
}

$required = @(
    "assets\models\gesture_recognizer.task",
    "assets\dll\bin\libfluidsynth-3.dll",
    "assets\dll\bin\fluidsynth.exe",
    "assets\sf\FluidR3_GM.sf2",
    "assets\score\theme.mid",
    "assets\score\theme.json"
)
$missing = $required | Where-Object { -not (Test-Path (Join-Path $root $_)) }
if ($missing) {
    Write-Host "[FAIL] 缺少以下必需文件（需手工准备，见 ENV_REPORT.md）:"
    $missing | ForEach-Object { Write-Host "       $_" }
    exit 1
}

if ($Force -and (Test-Path $venv)) {
    Write-Host "Removing existing venv..."
    Remove-Item -LiteralPath $venv -Recurse -Force
}

if (-not (Test-Path $py)) {
    & py -3.12 -c "import sys" 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[FAIL] 未找到 Python 3.12。请先执行: winget install -e --id Python.Python.3.12"
        exit 1
    }
    Write-Host "Creating venv: $venv"
    & py -3.12 -m venv $venv
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

Write-Host "Installing dependencies (Tsinghua mirror)..."
& $py -m pip install -U pip -i https://pypi.tuna.tsinghua.edu.cn/simple
& $py -m pip install -r (Join-Path $root "requirements.txt") -i https://pypi.tuna.tsinghua.edu.cn/simple
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "`n=== env_check ==="
& $py (Join-Path $root "tools\env_check.py")
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "`n=== audio_probe ==="
& $py (Join-Path $root "tools\audio_probe.py")
exit $LASTEXITCODE

