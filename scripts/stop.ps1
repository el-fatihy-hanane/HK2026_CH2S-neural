param([switch]$Lab)
. "$PSScriptRoot/common.ps1"
Set-NeuralTarget $Lab.IsPresent
Invoke-Compose stop -t 120
