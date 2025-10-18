# restart-flask.ps1
# Stops any running python process for app.py and starts a fresh Flask dev server.
# Usage: ./restart-flask.ps1

$project = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $project

Write-Host "Stopping any running app.py python processes..."
# find python processes running app.py
$procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'app.py' -and $_.Name -match 'python' }
if($procs){
    foreach($p in $procs){
        try{ Write-Host "Killing PID $($p.ProcessId) - $($p.CommandLine)"; Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }catch{}
    }
} else { Write-Host "No running app.py processes found." }

# Force token for dev to avoid accidental boolean values from earlier runs
$env:ORBAT_API_TOKEN = '101romeo'

Write-Host "Starting Flask app (app.py) in background..."
# Start in new window so it stays running
Start-Process -FilePath python -ArgumentList 'app.py' -WorkingDirectory $project
Write-Host "Started. Give it a second and then open http://127.0.0.1:5000/admin"
