# Sets up the venv, installs dependencies, downloads Chromium for Playwright.
# Idempotent — safe to re-run.

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

if (-not (Test-Path ".venv")) {
    Write-Host "Creating venv..."
    python -m venv .venv
}

$python = Join-Path $repoRoot ".venv\Scripts\python.exe"

Write-Host "Upgrading pip..."
& $python -m pip install --upgrade pip

Write-Host "Installing project + dev deps..."
& $python -m pip install -e ".[dev]"

Write-Host "Installing Chromium for Playwright..."
& $python -m playwright install chromium

if (-not (Test-Path "profile.yaml")) {
    Write-Host ""
    Write-Host "Next: copy profile.yaml.example to profile.yaml and fill in your details."
    Write-Host "  copy profile.yaml.example profile.yaml"
}

Write-Host ""
Write-Host "Done. Run a manual test with: .\scripts\run.ps1 --ignore-window --dry-run --show wicked"
