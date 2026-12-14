param([switch]$Lab,[switch]$Build)
. "$PSScriptRoot/common.ps1"
Set-NeuralTarget $Lab.IsPresent
$active=docker compose ls --format json | ConvertFrom-Json
Confirm-Exit
if ($active | Where-Object {$_.Name -like 'hk2026-*' -and $_.Name -ne $Project}) {throw 'Arreter la pile active'}
if ($Build) {Invoke-Compose build --pull=false api}
Invoke-Compose up -d --pull never --wait --wait-timeout 240
for ($n=0;$n -lt 25;$n++) {
 $health=Invoke-RestMethod "$Base/health"
 if ($health.status -eq 'healthy') { $health | ConvertTo-Json; return }
 Start-Sleep -Seconds 2
}
throw 'Dependance indisponible'
