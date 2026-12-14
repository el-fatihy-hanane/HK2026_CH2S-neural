param([switch]$Lab,[switch]$Stats)
. "$PSScriptRoot/common.ps1"
Set-NeuralTarget $Lab.IsPresent
Invoke-Compose ps -a
foreach ($path in 'health','storage/status','integrity/status') {Invoke-RestMethod "$Base/$path" | ConvertTo-Json -Depth 5}
(Invoke-WebRequest -UseBasicParsing "$Base/metrics").Content -split "\n" | Select-String '^hk_replication_'
'select current_database(),count(*),sum(event_count),(select count(*) from spool),(select count(*) from deliveries) from custody; show fsync; show synchronous_commit;' | docker compose exec -T hot sh -c 'psql -X -v ON_ERROR_STOP=1 -U $POSTGRES_USER -d $POSTGRES_DB'
Confirm-Exit
if ($Stats) {Invoke-Compose stats --no-stream}
