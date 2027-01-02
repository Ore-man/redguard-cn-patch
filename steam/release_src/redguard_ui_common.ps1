#requires -Version 5.1
# Common helper functions for the Redguard Steam Chinese Patch installer.

function Get-Sha256 {
    param([Parameter(Mandatory=$true)][string]$Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Write-Info { param([string]$Message) Write-Host $Message -ForegroundColor Cyan }
function Write-Ok   { param([string]$Message) Write-Host $Message -ForegroundColor Green }
function Write-Note { param([string]$Message) Write-Host $Message -ForegroundColor Yellow }
function Write-Err  { param([string]$Message) Write-Host $Message -ForegroundColor Red }

function Read-JsonFile {
    param([Parameter(Mandatory=$true)][string]$Path)
    return (Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json)
}

function Test-RedguardDirectory {
    param([string]$Path)
    if ([string]::IsNullOrWhiteSpace($Path)) { return $false }
    try { return [System.IO.Directory]::Exists($Path) } catch { return $false }
}

function Get-RedguardNormalizedPath {
    param([string]$Path)
    if ([string]::IsNullOrWhiteSpace($Path)) { return $null }
    try {
        $full = [System.IO.Path]::GetFullPath($Path.Trim().Trim('"').Trim("'")).TrimEnd('\')
        if ($full -match '^[A-Za-z]:$') { $full += '\' }
        return $full
    } catch {
        return $null
    }
}

function Get-SteamLibraryRoots {
    $steamRoots = New-Object System.Collections.Generic.List[string]
    $registryKeys = @(
        'HKCU:\Software\Valve\Steam',
        'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam',
        'HKLM:\SOFTWARE\Valve\Steam'
    )
    foreach ($key in $registryKeys) {
        if (-not (Test-Path -LiteralPath $key)) { continue }
        $item = Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue
        if ($null -eq $item) { continue }
        foreach ($name in @('SteamPath','InstallPath')) {
            $value = $item.PSObject.Properties[$name]
            if ($null -ne $value -and $value.Value) { $steamRoots.Add([string]$value.Value) }
        }
    }
    foreach ($p in @(
        'C:\Program Files (x86)\Steam',
        'C:\Program Files\Steam',
        'C:\Steam',
        'C:\SteamLibrary',
        'D:\SteamLibrary', 'E:\SteamLibrary', 'F:\SteamLibrary',
        'G:\SteamLibrary', 'H:\SteamLibrary', 'I:\SteamLibrary',
        'J:\SteamLibrary', 'N:\SteamLibrary'
    )) { $steamRoots.Add($p) }

    $libraries = New-Object System.Collections.Generic.List[string]
    foreach ($root in $steamRoots) {
        if (-not $root) { continue }
        $lib = Get-RedguardNormalizedPath -Path $root
        # Never hand a non-existent drive/path to Join-Path or Test-Path:
        # under $ErrorActionPreference = 'Stop' that aborts detection on
        # machines without every hard-coded drive letter (for example E:).
        if (-not $lib -or -not (Test-RedguardDirectory $lib)) { continue }
        $libraries.Add($lib)
        foreach ($rel in @('steamapps\libraryfolders.vdf','config\libraryfolders.vdf')) {
            $vdf = [System.IO.Path]::Combine($lib, $rel)
            if (-not [System.IO.File]::Exists($vdf)) { continue }
            $text = Get-Content -LiteralPath $vdf -Raw -ErrorAction SilentlyContinue
            if (-not $text) { continue }
            foreach ($m in [regex]::Matches($text, '"path"\s+"([^"]+)"')) {
                $parsed = Get-RedguardNormalizedPath -Path ($m.Groups[1].Value.Replace('\\','\'))
                if ($parsed -and (Test-RedguardDirectory $parsed)) { $libraries.Add($parsed) }
            }
            foreach ($m in [regex]::Matches($text, '"(\d+)"\s+"([A-Za-z]:[^"]+)"')) {
                $parsed = Get-RedguardNormalizedPath -Path ($m.Groups[2].Value.Replace('\\','\'))
                if ($parsed -and (Test-RedguardDirectory $parsed)) { $libraries.Add($parsed) }
            }
        }
    }
    return @($libraries | Select-Object -Unique)
}

function Resolve-RedguardInstallDir {
    param([string]$Path)
    if (-not $Path) { return $null }
    try {
        $p = $Path.Trim().Trim('"').Trim("'")
        if (-not $p) { return $null }
        if ([System.IO.File]::Exists($p)) {
            if ([System.IO.Path]::GetFileName($p) -ieq 'RG.EXE') {
                $p = [System.IO.Path]::GetDirectoryName($p)
            } else {
                return $null
            }
        }
        if (-not [System.IO.Directory]::Exists($p)) { return $null }
        $full = [System.IO.Path]::GetFullPath($p).TrimEnd('\')
        if ($full -match '^[A-Za-z]:$') { $full += '\' }
        if ([System.IO.File]::Exists([System.IO.Path]::Combine($full, 'RG.EXE'))) { return $full }
        $nested = [System.IO.Path]::Combine($full, 'Redguard')
        if ([System.IO.File]::Exists([System.IO.Path]::Combine($nested, 'RG.EXE'))) { return $nested }
        return $null
    } catch {
        return $null
    }
}

function Get-RedguardGameDirs {
    $candidates = New-Object System.Collections.Generic.List[string]
    $libraries = @(Get-SteamLibraryRoots)
    foreach ($lib in $libraries) {
        foreach ($rel in @(
            'steamapps\common\The Elder Scrolls Adventures Redguard\Redguard',
            'steamapps\common\The Elder Scrolls Adventures Redguard',
            'SteamApps\common\The Elder Scrolls Adventures Redguard\Redguard',
            'SteamApps\common\The Elder Scrolls Adventures Redguard'
        )) {
            $candidates.Add([System.IO.Path]::Combine($lib, $rel))
        }
    }
    foreach ($root in @('C:\Program Files (x86)\Steam','C:\Program Files\Steam','C:\Steam')) {
        $candidates.Add([System.IO.Path]::Combine($root, 'steamapps\common\The Elder Scrolls Adventures Redguard'))
    }
    foreach ($drive in @(Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue)) {
        if ($drive.Root -notmatch '^[A-Za-z]:\\$') { continue }
        foreach ($rel in @(
            'SteamLibrary\steamapps\common\The Elder Scrolls Adventures Redguard',
            'Steam\steamapps\common\The Elder Scrolls Adventures Redguard',
            'SteamApps\common\The Elder Scrolls Adventures Redguard'
        )) { $candidates.Add([System.IO.Path]::Combine($drive.Root, $rel)) }
    }
    $seen = @{}
    $unique = @()
    foreach ($c in $candidates) {
        $resolved = Resolve-RedguardInstallDir -Path $c
        if ($resolved) {
            $key = $resolved.ToLowerInvariant()
            if (-not $seen.ContainsKey($key)) {
                $seen[$key] = $true
                $unique += $resolved
            }
        }
    }
    return @($unique)
}

function Resolve-RedguardGameDir {
    param([string]$GameDir = '')
    if ($GameDir) {
        $resolved = Resolve-RedguardInstallDir -Path $GameDir
        if ($resolved) { return $resolved }
        throw "指定的目录不是有效的 Steam 版 Redguard 游戏目录（需要 Redguard\RG.EXE）：$GameDir"
    }
    $found = @(Get-RedguardGameDirs)
    if ($found.Count -eq 1) { return $found[0] }
    if ($found.Count -gt 1) {
        throw ("自动发现多个 Steam 版 Redguard 目录，请使用 -GameDir 指定：`r`n{0}" -f ($found -join "`r`n"))
    }
    throw "未能自动找到 Steam 版 Redguard 目录。请使用 -GameDir 指向包含 RG.EXE 的 Redguard 文件夹。"
}

function Clear-ReadOnly {
    param([Parameter(Mandatory=$true)][string]$Path)
    if (Test-Path -LiteralPath $Path) {
        $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
        if ($null -ne $item -and $item.IsReadOnly) { $item.IsReadOnly = $false }
    }
}

function Restore-BackupFiles {
    param(
        [Parameter(Mandatory=$true)][string]$GameDir,
        [Parameter(Mandatory=$true)][string]$BackupDir
    )
    $bmPath = Join-Path $BackupDir 'backup_manifest.json'
    if (-not (Test-Path -LiteralPath $bmPath)) { throw "备份清单不存在：$bmPath" }
    $bm = Read-JsonFile $bmPath
    foreach ($entry in @($bm.files)) {
        $rel = [string]$entry.path
        $relWin = $rel -replace '/', '\'
        $src = Join-Path $BackupDir $relWin
        $dst = Join-Path $GameDir $relWin
        if (-not (Test-Path -LiteralPath $src)) { throw "备份文件缺失：$src" }
        if (Test-Path -LiteralPath $dst) { Clear-ReadOnly $dst }
        $parent = Split-Path -Parent $dst
        if ($parent -and (-not (Test-Path -LiteralPath $parent))) {
            $null = New-Item -ItemType Directory -Force -Path $parent
        }
        Copy-Item -LiteralPath $src -Destination $dst -Force
    }
}

function Invoke-RtxPatch {
    param(
        [Parameter(Mandatory=$true)][string]$RtxPath,
        [Parameter(Mandatory=$true)][string]$PatchPath,
        [Parameter(Mandatory=$true)][string]$ExpectedOriginalSha256,
        [Parameter(Mandatory=$true)][string]$ExpectedFinalSha256
    )
    $patch = [System.IO.File]::ReadAllBytes($PatchPath)
    if ($patch.Length -lt 112) { throw "RTX 补丁文件损坏（太短）。" }
    $magic = @(0x52,0x47,0x52,0x54,0x58,0x31,0x00,0x00)
    for ($i = 0; $i -lt 8; $i++) {
        if ($patch[$i] -ne $magic[$i]) { throw "RTX 补丁标识无效。" }
    }
    if ([BitConverter]::ToUInt32($patch, 8) -ne 1) { throw "RTX 补丁版本不支持。" }
    $changeCount = [BitConverter]::ToUInt32($patch, 12)
    $origSize = [BitConverter]::ToUInt64($patch, 16)
    $prefixLen = [BitConverter]::ToUInt64($patch, 24)
    $finalSize = [BitConverter]::ToUInt64($patch, 32)
    $tailLen = [BitConverter]::ToUInt64($patch, 40)
    $origSha = ([BitConverter]::ToString($patch, 48, 32) -replace '-', '').ToLowerInvariant()
    $finalSha = ([BitConverter]::ToString($patch, 80, 32) -replace '-', '').ToLowerInvariant()
    if ($origSha -ne $ExpectedOriginalSha256.ToLowerInvariant()) { throw "RTX 补丁的原文件哈希与清单不一致。" }
    if ($finalSha -ne $ExpectedFinalSha256.ToLowerInvariant()) { throw "RTX 补丁的目标哈希与清单不一致。" }
    $rtxInfo = Get-Item -LiteralPath $RtxPath -Force
    if ($rtxInfo.Length -ne [int64]$origSize) { throw "ENGLISH.RTX 大小不符。" }
    if ((Get-Sha256 $RtxPath) -ne $ExpectedOriginalSha256.ToLowerInvariant()) {
        throw "ENGLISH.RTX 不是原始未修改版本，无法应用补丁。"
    }
    $fs = $null
    try {
        $fs = [System.IO.File]::Open($RtxPath, [System.IO.FileMode]::Open, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)
        $pos = 112
        for ($i = 0; $i -lt $changeCount; $i++) {
            if ($pos + 12 -gt $patch.Length) { throw "RTX 补丁数据不完整。" }
            $off = [BitConverter]::ToUInt64($patch, $pos); $pos += 8
            $len = [BitConverter]::ToUInt32($patch, $pos); $pos += 4
            if ($pos + $len -gt $patch.Length) { throw "RTX 补丁数据越界。" }
            $fs.Position = [int64]$off
            $fs.Write($patch, $pos, [int]$len)
            $pos += [int]$len
        }
        if (($pos + [int64]$tailLen) -ne $patch.Length) { throw "RTX 补丁尾部长度不符。" }
        $fs.SetLength([int64]$prefixLen)
        $fs.Position = [int64]$prefixLen
        $fs.Write($patch, $pos, [int]$tailLen)
        $fs.Flush()
    } finally {
        if ($null -ne $fs) { $fs.Dispose() }
    }
    if ((Get-Item -LiteralPath $RtxPath -Force).Length -ne [int64]$finalSize) { throw "打补丁后的 ENGLISH.RTX 大小不符。" }
    if ((Get-Sha256 $RtxPath) -ne $ExpectedFinalSha256.ToLowerInvariant()) { throw "打补丁后的 ENGLISH.RTX 哈希不符。" }
}
