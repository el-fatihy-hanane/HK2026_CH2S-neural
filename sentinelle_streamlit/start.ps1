$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$exe = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $exe)) {throw 'Environnement .venv absent. Consulter README.md.'}
$env:PYTHONDONTWRITEBYTECODE='1'
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS='false'
& $exe -c "import sys,streamlit,plotly,pandas,bs4,numpy; assert sys.version_info[:2]==(3,12)"
if ($LASTEXITCODE) {throw 'Verifier Python 3.12 et requirements.txt'}
if (!$env:HK_RESULTATS) {$env:HK_RESULTATS=Join-Path $PSScriptRoot '..\..\sentinelle-local\results'}
$env:HK_RESULTATS=(Resolve-Path $env:HK_RESULTATS).Path
foreach ($f in 'predictions.csv','qualite.json','alertes.jsonl'){
    if (!(Test-Path (Join-Path $env:HK_RESULTATS $f) -PathType Leaf)) {throw "Fichier absent $f"}
}
if (!(Test-Path '..\HK2026_PHASE2_neural-hack\rapport_validation.json')) {throw 'Rapport de validation absent'}
if ([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners().Port -contains 8501) {throw 'Port 8501 occupe'}
New-Item -ItemType Directory -Force .local | Out-Null
$app=Join-Path $PSScriptRoot 'app.py'
$arguments='-m streamlit run "'+$app+'" --server.address 127.0.0.1 --server.port 8501 --server.headless true'
$proc=Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput '.local\server.log' -RedirectStandardError '.local\errors.log'
for ($i=0;$i -lt 50;$i++){
    if ($proc.HasExited) {throw 'Echec Streamlit. Voir .local\errors.log'}
    $listener=Get-NetTCPConnection -State Listen -LocalPort 8501 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener){
        $owner=Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
        if (($owner.ProcessId -ne $proc.Id -and $owner.ParentProcessId -ne $proc.Id) -or !$owner.CommandLine.Contains($app)) {throw 'Processus inattendu'}
        @{id=$owner.ProcessId;created=$owner.CreationDate.ToUniversalTime().Ticks.ToString();exe=$owner.ExecutablePath} | ConvertTo-Json | Set-Content .local\pid.json
        try {if ((Invoke-RestMethod 'http://127.0.0.1:8501/_stcore/health' -TimeoutSec 2) -eq 'ok'){Write-Output 'http://127.0.0.1:8501';exit 0}} catch {}
    }
    Start-Sleep -Milliseconds 500
}
throw 'Demarrage incomplet. Voir .local\errors.log'
