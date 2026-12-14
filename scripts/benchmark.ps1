param([ValidateSet('Short','A','B','OfficialA','RampB','OpenB','FreshA','ShortOfficial','Low','Client','Micro')][string]$Case='Short')
. "$PSScriptRoot/common.ps1"
Assert-Lab
switch ($Case) {
 'Short' {
    $run='run'+(Get-Date -Format yyyyMMddHHmmss)
    Invoke-DevPython api/tests/profile_local.py $run 2 12
 }
 'OfficialA' {Invoke-DevPython api/tests/campaign6.py A}
 'FreshA' {Invoke-DevPython api/tests/campaign6.py fresh}
 'ShortOfficial' {Invoke-DevPython api/tests/campaign6.py short}
 'OpenB' {Invoke-DevPython api/tests/openB6.py}
 'RampB' {Invoke-DevPython api/tests/campaign6.py B}
 'Low' {Invoke-DevPython api/tests/campaign6.py low}
 'Client' {Invoke-DevPython api/tests/client_diag.py}
 'Micro' {Invoke-DevPython api/tests/run_isolate6.py}
 default {Invoke-DevPython scripts/neural_generator.py $Case}
}

