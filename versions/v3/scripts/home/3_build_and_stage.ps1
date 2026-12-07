# Builds every test configuration from one baseline export and copies the XML files into editor data.
# Usage: .\3_build_and_stage.ps1 -Baseline research\exports_local\p5_mikelinho.xml -Tag mik
# Existing files in editor data are never overwritten (use another -Tag).
param([Parameter(Mandatory)][string]$Baseline, [Parameter(Mandatory)][string]$Tag)
. (Join-Path $PSScriptRoot "common.ps1")
Set-Location $Project
$base = (Resolve-Path $Baseline).Path
$dir = Join-Path $Project "research\exports_local\builds\$Tag"
New-Item -ItemType Directory -Force $dir | Out-Null
$sets = [ordered]@{
    B0 = ""; B1A = "registration:A"; B1B = "registration:B"; B1C = "registration:C"; B1D = "registration:D"
    B31 = "calendar:B31"; B3 = "calendar"; B4test = "club"; B5pre = "registration:D,calendar:B31"
}
foreach ($name in $sets.Keys) {
    $config = if ($name -eq "B4test") { "configs\club_test.json" } else { "configs\estonia.json" }
    $out = Join-Path $dir "$name.xml"
    $argv = @("src\fm26wb\estonia\build.py", $config, $out, "--baseline", $base)
    if ($sets[$name]) { $argv += @("--modules", $sets[$name]) }
    & py -3 -I @argv | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Warning "$name was NOT built (see message above)"; continue }
    $dst = Join-Path $EditorData "p5_${Tag}_$name.xml"
    if (Test-Path $dst) { Write-Warning "exists, not overwritten: $dst" } else { Copy-Item $out $dst; "staged $dst" }
}
Invoke-Py src\fm26wb\inspect_rules.py calendar configs\estonia.json (Join-Path $dir "B31.xml") | Out-File (Join-Path $dir "B31.calendar.json") -Encoding utf8
"reports: $dir"
