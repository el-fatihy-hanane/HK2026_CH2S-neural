param([Parameter(Mandatory=$true)][string]$Label)
. "$PSScriptRoot/common.ps1"
if ($Label -notmatch '^[a-zA-Z0-9-]+$') {throw 'Nom invalide'}
Invoke-DevPython scripts/pack.py $Label
