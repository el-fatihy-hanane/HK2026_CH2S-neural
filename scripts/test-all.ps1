param([switch]$Lab,[switch]$Validate)
. "$PSScriptRoot/common.ps1"
Set-NeuralTarget $Lab.IsPresent
$kit=(Resolve-Path '../Phase 1 HK_2026/KIT').Path
$tests=(Resolve-Path api/tests).Path
Invoke-Compose run --rm --no-deps -T -e PYTHONPATH=/srv -e HK_KIT=/kit -v "${kit}:/kit:ro" -v "${tests}:/srv/api/tests:ro" api python /srv/api/tests/check_local.py
if ($Lab) {
 Assert-Lab
 foreach ($case in 'Routes','D','C','F','G','Cold','Worm','Keys','Refusals','Dash') { & "$PSScriptRoot/demo.ps1" -Case $case }
}
if ($Validate) {
 if ($Lab) {throw 'Validation sur la pile principale uniquement'}
 Set-NeuralTarget $false
 $submission=(Get-Location).Path
 Set-Location '../Phase 1 HK_2026'
 Invoke-DevPython KIT/validator-public/validate.py --submission $submission --base-url $Base --report "$submission/preuves/validation/live.json"
 Invoke-DevPython KIT/scripts/preflight-submission.py $submission --stage final
}

