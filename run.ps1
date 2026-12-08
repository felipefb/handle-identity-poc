# Same targets as the Makefile, for Windows. Usage: .\run.ps1 [all|replay|check|test|trace|pr17]
param([string]$Target = 'all')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$Py = if ($env:PY) { $env:PY } else { 'python' }
$Scratch = if ($env:HANDLE_TMP) { $env:HANDLE_TMP } else { Join-Path $PSScriptRoot '.scratch\tmp' }
New-Item -ItemType Directory -Force -Path $Scratch | Out-Null
$env:TMP = $Scratch; $env:TEMP = $Scratch; $env:PYTHONDONTWRITEBYTECODE = '1'
$Versions = if ($env:VERSIONS) { $env:VERSIONS -split ' ' } else { @('v1', 'v2') }
$Customer = if ($env:CUSTOMER) { $env:CUSTOMER } else { 'Joao Pedro da Costa Lima' }
$AsOf = if ($env:AS_OF) { $env:AS_OF } else { '2026-11-09' }
$RuleVersion = if ($env:RULE_VERSION) { $env:RULE_VERSION } else { 'v2' }

function Run([string[]]$Arguments) {
    & $Py -I -X utf8 @Arguments
    if ($LASTEXITCODE -ne 0) { throw "failed ($LASTEXITCODE): $Arguments" }
}
function Replay { Run (@('poc/replay/replay_identity.py', '--lab', 'lab', '--pristine', 'lab_pristine', '--versions') + $Versions + @('--out', 'evidence')) }
function Check { Run @('poc/checks/check_identity.py', 'evidence/identity/summary.json', 'poc/checks/expected_identity.json') }
function Test { Run @('-m', 'unittest', 'discover', '-s', 'poc/tests', '-v') }
function Trace { Run @('poc/trace.py', '--customer', $Customer, '--as-of', $AsOf, '--rule-version', $RuleVersion) }
function Pr17 { Run @('poc/checks/check_pr17.py', "$Scratch\pr17_copy", $Scratch, '--build-from', 'lab_pristine', 'lab/changes/agent-pr-17/files'); Run @('poc/checks/check_pr17_on_rule.py', "$Scratch\pr17v2", $Scratch) }

switch ($Target) {
    'all' { Replay; Check; Test; Trace }
    'replay' { Replay }
    'check' { Check }
    'test' { Test }
    'trace' { Trace }
    'pr17' { Pr17 }
    default { Write-Error "usage: .\run.ps1 [all|replay|check|test|trace|pr17]"; exit 2 }
}
