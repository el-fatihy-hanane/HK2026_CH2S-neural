$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONUTF8='1'
$env:PYTHONPATH='api;api/tests'
$env:PYTHONDONTWRITEBYTECODE='1'
function Confirm-Exit { if ($LASTEXITCODE -ne 0) { throw "Echec ($LASTEXITCODE)" } }
function Invoke-Compose { docker compose @args; Confirm-Exit }
function Invoke-DevPython { py -3.12 @args; Confirm-Exit }
function Set-NeuralTarget([bool]$IsLab) {
 foreach ($k in 'COMPOSE_ENV_FILES','COMPOSE_FILE','COMPOSE_PROJECT_NAME','HK_PUBLIC_PORT','HK_GRAFANA_PORT') {
    [Environment]::SetEnvironmentVariable($k,$null,'Process')
 }
 $script:Port=19443
 if ($IsLab) {
    $script:Port=29443
    $env:COMPOSE_ENV_FILES='tmp/.env'; $env:HK_PUBLIC_PORT='29443'; $env:HK_GRAFANA_PORT='29300'; $env:COMPOSE_PROJECT_NAME='hk2026-neural-final'; $env:COMPOSE_FILE='docker-compose.yml;api/tests/profile.yml'; 
    if (!(Test-Path tmp/.env)) { Invoke-DevPython scripts/init_env.py lab }
 } elseif (!(Test-Path .env)) { throw 'Fichier .env absent. Voir START_HERE.md' }
 $model=docker compose config --format json | ConvertFrom-Json
 Confirm-Exit
 $script:Project=$model.name
 if ($IsLab -and $Project -ne 'hk2026-neural-final') {throw 'Laboratoire incorrect'}
 if (!$IsLab -and $Project -notin @('hk2026-neural-hack','hk2026-mon-equipe')) {throw 'Projet inattendu'}
 if ($IsLab -and (Test-Path .env)) {
    $main=Get-Content .env
    foreach ($key in 'HK_MASTER_KEY','HK_JURY_TOKEN','HK_DB_PASSWORD') {
        $value=$model.services.api.environment.$key
        if (!$value -or ($main -contains "$key=$value")) {throw 'Secrets de laboratoire non isoles'}
    }
 }
 $script:Base="http://127.0.0.1:$Port"
}
function Assert-Lab {
 Set-NeuralTarget $true
 if ((Invoke-Compose port api 8080) -notmatch ':29443$') {throw 'Demarrer start.ps1 -Lab'}
 if ((Invoke-RestMethod "$Base/health").status -ne 'healthy') {throw 'Laboratoire non pret'}
}
function Invoke-Inside([string]$File) {
 Get-Content -Raw -Encoding UTF8 $File | docker compose exec -T api python -
 Confirm-Exit
}

