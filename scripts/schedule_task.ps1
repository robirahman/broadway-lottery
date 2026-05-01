# Registers a Windows Task Scheduler entry that runs the prefiller daily at 08:00 local time.
# Re-running this script replaces any existing task with the same name.

$ErrorActionPreference = "Stop"

$taskName = "BroadwayLotteryPrefiller"
$repoRoot = Split-Path -Parent $PSScriptRoot
$runScript = Join-Path $repoRoot "scripts\run.ps1"

if (-not (Test-Path $runScript)) {
    Write-Error "run.ps1 not found at $runScript"
    exit 1
}

$action = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$runScript`"" `
    -WorkingDirectory $repoRoot

$trigger = New-ScheduledTaskTrigger -Daily -At 8:00am

$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -WakeToRun

# Run as the current user, only when logged on, so the headed browser can appear.
$principal = New-ScheduledTaskPrincipal `
    -UserId $env:USERNAME `
    -LogonType Interactive `
    -RunLevel Limited

if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
    Write-Host "Removing existing task $taskName..."
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
}

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Description "Opens Broadway lottery tabs with name/email pre-filled. User solves CAPTCHAs and submits."

Write-Host ""
Write-Host "Registered '$taskName' to run daily at 8:00 AM."
Write-Host "View/edit it in: taskschd.msc  (Task Scheduler Library)"
Write-Host ""
Write-Host "Test it now:  Start-ScheduledTask -TaskName $taskName"
