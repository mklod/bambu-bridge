# Deploys bambu-bridge to C:\Tools\ss-bambu-bridge and registers the logon task.
# Run from anywhere: powershell -ExecutionPolicy Bypass -File scripts\install.ps1
# Idempotent - safe to re-run after updating the repo.

$ErrorActionPreference = "Stop"
$repo = Split-Path $PSScriptRoot -Parent
$dest = "C:\Tools\ss-bambu-bridge"
$taskName = "SSBambuBridge"

# locate pythonw (no-console python)
$pythonw = (Get-Command pythonw -ErrorAction SilentlyContinue).Source
if (-not $pythonw) {
    $pythonw = "$env:LOCALAPPDATA\Programs\Python\Python312\pythonw.exe"
}
if (-not (Test-Path $pythonw)) { throw "pythonw.exe not found - install Python 3.10+" }

# dependency
python -m pip install --quiet paho-mqtt

# deploy files
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item "$repo\bridge.py", "$repo\template.gcode.3mf" $dest -Force
if (-not (Test-Path "$dest\config.json")) {
    if (Test-Path "$repo\config.json") {
        Copy-Item "$repo\config.json" $dest
    } else {
        Copy-Item "$repo\config.example.json" "$dest\config.json"
        Write-Warning "Edit $dest\config.json with your printer's IP / serial / access code!"
    }
}

# stop a running instance so the task restart picks up the new code
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "bridge\.py" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -Confirm:$false }

# register logon task (pythonw = windowless, no VBS wrapper needed)
$action = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$dest\bridge.py`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit 0
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null

Start-ScheduledTask -TaskName $taskName
Start-Sleep -Seconds 3

$port = (Get-Content "$dest\config.json" | ConvertFrom-Json).listen_port
try {
    $v = Invoke-RestMethod "http://127.0.0.1:$port/api/version" -TimeoutSec 5
    Write-Host "OK: bridge running - $($v.text)"
} catch {
    Write-Warning "bridge did not answer on port $port - check $dest\bridge.log"
}
