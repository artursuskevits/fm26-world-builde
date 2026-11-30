# Prepares the minimal manual experiment (docs/MANUAL_EXPERIMENT_ADVANCED_RULES.md).
# Copies COPIES of research mods into the editor's "editor data" folder under the prefix zz_research_ so that the
# editor's File > Load Editor Data dialog can list them. Nothing existing is modified or overwritten.
# Undo with scripts/manual_experiment_cleanup.ps1.
$root = Split-Path -Parent $PSScriptRoot
$dest = Join-Path $env:USERPROFILE "Documents\Sports Interactive\Football Manager 26\editor data"
$map = @{
  "Remove international friendly v4.0.fmf" = "zz_research_remove_friendly.fmf"
  "UEFA Super League.fmf"                  = "zz_research_uefa_super_league.fmf"
  "Tower of Icarus  by Nimrod v4.0.fmf"    = "zz_research_tower_of_icarus.fmf"
}
foreach ($k in $map.Keys) {
  $src = Join-Path $root ("research\mods_copy\" + $k)
  $dst = Join-Path $dest $map[$k]
  if (Test-Path $dst) { Write-Host "exists, skipped: $($map[$k])"; continue }
  Copy-Item -LiteralPath $src -Destination $dst
  Write-Host "copied -> $($map[$k])"
}
Write-Host "Done. Open the editor (nothing pending), follow docs/MANUAL_EXPERIMENT_ADVANCED_RULES.md."
