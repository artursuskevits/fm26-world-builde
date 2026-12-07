# Audits a fresh editor export and compares it with another. Usage:
#   .\2_audit_export.ps1 -Export p5_mikelinho.xml -Other p5_d6.xml
# Bare file names are looked up in the editor data folder.
param([Parameter(Mandatory)][string]$Export, [string]$Other)
. (Join-Path $PSScriptRoot "common.ps1")
function Resolve-Export([string]$p) {
    if (Test-Path $p) { return (Resolve-Path $p).Path }
    $q = Join-Path $EditorData $p
    if (Test-Path $q) { return $q }
    throw "export not found: $p"
}
$a = Resolve-Export $Export
$out = Join-Path $Project "research\exports_local\reports"
New-Item -ItemType Directory -Force $out | Out-Null
Copy-Item $a (Join-Path $Project "research\exports_local") -Force
$stem = [IO.Path]::GetFileNameWithoutExtension($a)
$tool = Join-Path $Project "src\fm26wb\inspect_rules.py"
Invoke-Py $tool audit $a | Tee-Object (Join-Path $out "$stem.audit.txt")
if ($Other) {
    $b = Resolve-Export $Other
    Invoke-Py $tool compare $a $b | Tee-Object (Join-Path $out "$stem.compare.txt")
    Invoke-Py $tool conflicts $a $b | Tee-Object (Join-Path $out "$stem.conflicts.txt")
}
