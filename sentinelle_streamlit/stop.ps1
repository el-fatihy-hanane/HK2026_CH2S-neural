$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if (!(Test-Path .local\pid.json)){Write-Output 'Aucun processus enregistre';exit 0}
$saved=Get-Content .local\pid.json -Raw|ConvertFrom-Json
$id=[int]$saved.id
$p=Get-CimInstance Win32_Process -Filter "ProcessId=$id"
if (!$p){Write-Output 'Deja arrete';exit 0}
$app=Join-Path $PSScriptRoot 'app.py'
$listener=Get-NetTCPConnection -State Listen -LocalPort 8501 -OwningProcess $id -ErrorAction SilentlyContinue
if (!$listener -or $p.ExecutablePath -ne $saved.exe -or $p.CreationDate.ToUniversalTime().Ticks.ToString() -ne $saved.created -or !$p.CommandLine.Contains($app) -or !$p.CommandLine.Contains('-m streamlit run') -or !$p.CommandLine.Contains('--server.port 8501')){throw 'Identite non confirmee. Aucun arret.'}
Stop-Process -Id $id -ErrorAction Stop
Write-Output 'Extension Sentinelle arretee'
