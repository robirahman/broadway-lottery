# Activates the venv and runs the lottery prefiller. Forwards extra args.

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repoRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Error "venv not found. Run .\scripts\install.ps1 first."
    exit 1
}

Set-Location $repoRoot
& $python -m broadway_lottery --root $repoRoot @args
exit $LASTEXITCODE
