# Moves companion DLLs (and their d2rloader\config\<name>.toml) that companions/manifest.json no longer lists out of a mod's
# plugin folder into a backup (#1920). The toolkit's prune only deletes files an earlier install recorded, so a companion that
# was installed before the record existed (or by another route) survives its removal from the manifest. core-* and aa-settings-host are ours.
# A dropped companion's config is named after its plugin id, not its DLL, and the toolkit may delete the DLL first, so
# those configs are listed here by the DLL that wrote them (#2687). Add a row when a companion is dropped or replaced.
$RetiredCompanionConfigs = @{
    "Item Roll Ranges.dll"                     = "item-roll-ranges.toml"
    "d2rl-celestialrayone-left-click-auras.dll" = "celestialrayone.left-click-auras.toml"
}
# Never moved: the retained Bind And Summon still reads the original BindAndSummon.dll's settings file.
$StillReadConfigs = @("bindandsummon.toml")
function Move-UnlistedCompanions {
    param([string]$Plugins, [string]$Manifest, [string]$Backup)
    $m = Get-Content $Manifest -Raw | ConvertFrom-Json
    $listed = @($m.companions | ForEach-Object { $_.files.PSObject.Properties.Value }) + @($m.project_files.PSObject.Properties.Value) |
        Where-Object { $_ } | ForEach-Object { Split-Path $_ -Leaf }
    $config = Join-Path (Split-Path $Plugins -Parent) "config"
    $stray = @(Get-ChildItem $Plugins -Filter *.dll -File -Force -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -notlike "core-*" -and $_.Name -ne "aa-settings-host.dll" -and $listed -notcontains $_.Name })
    $paths = @($stray | ForEach-Object { $_.FullName; Join-Path $config (($_.BaseName -replace '^d2rl-', '') + ".toml") })
    $paths += @($RetiredCompanionConfigs.Keys | Where-Object { $listed -notcontains $_ } | ForEach-Object { Join-Path $config $RetiredCompanionConfigs[$_] })
    foreach ($p in ($paths | Sort-Object -Unique)) {
        if ($StillReadConfigs -contains (Split-Path $p -Leaf) -or -not (Test-Path -LiteralPath $p)) { continue }
        New-Item -ItemType Directory -Force $Backup | Out-Null
        $dest = Join-Path $Backup (Split-Path $p -Leaf)
        if (Test-Path -LiteralPath $dest) { $dest = Join-Path $Backup "$([IO.Path]::GetFileNameWithoutExtension($p))-$(Get-Date -Format HHmmss)$([IO.Path]::GetExtension($p))" }
        Move-Item -LiteralPath $p $dest
        Write-Output "moved unlisted companion $(Split-Path $p -Leaf) -> $dest"
    }
}
