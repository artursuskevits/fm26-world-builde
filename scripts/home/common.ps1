# Shared helpers. File work only: nothing here starts the editor or the game or touches saves.
$ErrorActionPreference = "Stop"
$Project = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
# The Pre-Game Editor reads and writes its own "Editor 26" folder; the game folder is only a fallback.
$SiRoot = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Sports Interactive"
$EditorData = Join-Path $SiRoot "Editor 26\editor data"
if (-not (Test-Path $EditorData)) { $EditorData = Join-Path $SiRoot "Football Manager 26\editor data" }
$Mods = @{
    d6        = @{ id = "3604032698"; sha = "d2de473814592b93c7ff859d48ec0fbbe2d00006fb7613e0fad80ce24688f052" }
    mikelinho = @{ id = "3605337585"; sha = "14150498b2c9fb04f3976c08230aee90f2a80965da16a06b50b028e839b1a629" }
    timo_d2   = @{ id = "3599734889"; sha = $null }
}

function Get-SteamLibraries {
    $libs = @()
    $steam = (Get-ItemProperty "HKCU:\Software\Valve\Steam" -ErrorAction SilentlyContinue).SteamPath
    if ($steam) {
        $libs += $steam -replace "/", "\"
        $vdf = Join-Path $libs[0] "steamapps\libraryfolders.vdf"
        if (Test-Path $vdf) {
            foreach ($line in Get-Content $vdf) {
                if ($line -match '"path"\s+"([^"]+)"') { $libs += $Matches[1] -replace "\\\\", "\" }
            }
        }
    }
    $libs | Select-Object -Unique
}

function Find-WorkshopFmf([string]$Id) {
    $found = foreach ($lib in Get-SteamLibraries) {
        $dir = Join-Path $lib "steamapps\workshop\content\3551340\$Id"
        if (Test-Path $dir) { Get-ChildItem $dir -Filter *.fmf | Select-Object -First 1 }
    }
    $found | Select-Object -First 1
}

function Invoke-Py {
    & py -3 -I @args
    if ($LASTEXITCODE -ne 0) { throw "python failed: $args" }
}
