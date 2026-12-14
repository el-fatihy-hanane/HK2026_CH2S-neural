param([Parameter(Mandatory=$true)][string]$ProjectId)
. "$PSScriptRoot/common.ps1"
if ($ProjectId -notmatch '^hk2026-check-[a-z0-9]+$') { throw 'Identifiant de verification invalide' }
if ((Test-Path .env) -or (docker volume ls -q --filter "label=com.docker.compose.project=$ProjectId")) {throw 'Utiliser un extrait neuf et des volumes neufs'}
Confirm-Exit
if (docker ps -q --filter label=hk2026.role) {throw 'Arreter la pile du hackathon'}
Confirm-Exit
$env:COMPOSE_PROJECT_NAME=$ProjectId
$env:COMPOSE_FILE='docker-compose.yml;scripts/offline.yml'
Invoke-DevPython scripts/init_env.py main
$sw=[Diagnostics.Stopwatch]::StartNew()
try {
 Invoke-Compose build --no-cache --pull=false api
 Invoke-Compose up -d --pull never --wait --wait-timeout 250
 Invoke-Compose ps -a --format '{{.Service}} {{.Status}}'
 Invoke-Inside scripts/offline_probe.py
 Write-Output "Seconds $($sw.Elapsed.TotalSeconds)"
 docker network inspect "$($ProjectId)_application" "$($ProjectId)_data" --format '{{.Name}} {{.Internal}}'
 Confirm-Exit
} finally {Invoke-Compose stop -t 120}
