# Verifies MANIFEST.sha256 after unpacking the portable package.
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$bad = 0; $n = 0
foreach ($line in Get-Content (Join-Path $root "MANIFEST.sha256")) {
    $hash, $rel = $line -split "  ", 2
    $n++
    $path = Join-Path $root $rel
    if (-not (Test-Path $path) -or (Get-FileHash $path -Algorithm SHA256).Hash.ToLower() -ne $hash) { "BAD: $rel"; $bad++ }
}
"checked $n files, $bad problems"
