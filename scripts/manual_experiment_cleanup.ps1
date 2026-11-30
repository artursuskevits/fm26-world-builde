# Removes ONLY the files created by manual_experiment_prepare.ps1 (prefix zz_research_). Touches nothing else.
$dest = Join-Path $env:USERPROFILE "Documents\Sports Interactive\Football Manager 26\editor data"
Get-ChildItem -LiteralPath $dest -Filter "zz_research_*.fmf" | ForEach-Object { Write-Host "removing $($_.Name)"; Remove-Item -LiteralPath $_.FullName }
