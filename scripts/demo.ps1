param([ValidateSet('Routes','C','D','F','G','Cold','Worm','Keys','Dash','Refusals','Scale')][string]$Case='Routes')
. "$PSScriptRoot/common.ps1"
Assert-Lab
switch ($Case) {
 'Routes' {Invoke-DevPython api/tests/routes5.py}
 'Cold' {Invoke-Inside api/tests/cold_read.py}
 'Keys' {Invoke-Inside api/tests/fresh_keys.py}
 'Worm' {Invoke-DevPython api/tests/archive_check.py}
 'Refusals' {Invoke-Inside api/tests/refusals.py}
 'Dash' {Invoke-DevPython api/tests/metric_snapshot.py 29443; Invoke-DevPython api/tests/panels.py lab summary war A B C D F G}
 'Scale' {Invoke-DevPython api/tests/scale5.py}
 default {Invoke-DevPython api/tests/scenarios.py $Case}
}
