# Checks Python, runs the tests, finds the Workshop mods and copies them to backups\ with SHA-256.
. (Join-Path $PSScriptRoot "common.ps1")
Set-Location $Project
Invoke-Py -c "import sys; assert sys.version_info >= (3, 10), 'Python 3.10+ required'; print(sys.version)"
Invoke-Py -m unittest discover -s tests
"editor data: $EditorData  (exists: $(Test-Path $EditorData))"
New-Item -ItemType Directory -Force (Join-Path $Project "backups") | Out-Null
foreach ($name in $Mods.Keys) {
    $fmf = Find-WorkshopFmf $Mods[$name].id
    if (-not $fmf) { "$name : NOT DOWNLOADED (subscribe: https://steamcommunity.com/sharedfiles/filedetails/?id=$($Mods[$name].id))"; continue }
    $hash = (Get-FileHash $fmf.FullName -Algorithm SHA256).Hash.ToLower()
    $note = "new file"
    if ($Mods[$name].sha) { $note = if ($hash -eq $Mods[$name].sha) { "same version as audited at work" } else { "DIFFERENT version than at work" } }
    $copy = Join-Path $Project "backups\$name.$($hash.Substring(0,12)).fmf"
    if (-not (Test-Path $copy)) { Copy-Item $fmf.FullName $copy }
    "$name : $hash  [$note]"
}
