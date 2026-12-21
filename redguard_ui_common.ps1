#requires -Version 5.1
# Common helper functions for Redguard UI Chinese Patch installer/uninstaller.

function Get-Sha256 {
    param([Parameter(Mandatory=$true)][string]$Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Write-Info {
    param([string]$Message)
    Write-Host $Message -ForegroundColor Cyan
}

function Write-Ok {
    param([string]$Message)
    Write-Host $Message -ForegroundColor Green
}

function Write-Note {
    param([string]$Message)
    Write-Host $Message -ForegroundColor Yellow
}

function Write-Err {
    param([string]$Message)
    Write-Host $Message -ForegroundColor Red
}

function Read-JsonFile {
    param([Parameter(Mandatory=$true)][string]$Path)
    $raw = Get-Content -LiteralPath $Path -Raw -Encoding UTF8
    return ($raw | ConvertFrom-Json)
}

function Get-RedguardGameDirs {
    $candidates = New-Object System.Collections.Generic.List[string]

    $gogRoots = @(
        'HKLM:\SOFTWARE\WOW6432Node\GOG.com\Games',
        'HKLM:\SOFTWARE\GOG.com\Games',
        'HKCU:\SOFTWARE\GOG.com\Games'
    )
    foreach ($root in $gogRoots) {
        if (Test-Path -LiteralPath $root) {
            foreach ($key in @(Get-ChildItem -LiteralPath $root -ErrorAction SilentlyContinue)) {
                $item = Get-ItemProperty -LiteralPath $key.PSPath -ErrorAction SilentlyContinue
                if ($null -ne $item -and $null -ne $item.path) {
                    $p = [string]$item.path
                    if ($p -and (Test-Path -LiteralPath (Join-Path $p 'RGFX.EXE'))) {
                        $candidates.Add($p)
                    }
                }
            }
        }
    }

    $uninstallRoots = @(
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall',
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
        'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall'
    )
    foreach ($root in $uninstallRoots) {
        if (Test-Path -LiteralPath $root) {
            foreach ($key in @(Get-ChildItem -LiteralPath $root -ErrorAction SilentlyContinue)) {
                $item = Get-ItemProperty -LiteralPath $key.PSPath -ErrorAction SilentlyContinue
                if ($null -ne $item -and $item.DisplayName -match 'Redguard') {
                    $p = [string]$item.InstallLocation
                    if ($p -and (Test-Path -LiteralPath (Join-Path $p 'RGFX.EXE'))) {
                        $candidates.Add($p)
                    }
                }
            }
        }
    }

    $driveRoots = @()
    foreach ($drive in @(Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue)) {
        if ($drive.Root -match '^[A-Za-z]:\\$') {
            $driveRoots += $drive.Root
        }
    }
    $rels = @(
        'GOG Galaxy\games\Redguard\Redguard',
        'GOG Galaxy\Games\Redguard\Redguard',
        'GOG Games\Redguard',
        'Games\Redguard',
        'Program Files (x86)\GOG Galaxy\Games\Redguard'
    )
    foreach ($root in $driveRoots) {
        foreach ($rel in $rels) {
            $p = Join-Path $root $rel
            if (Test-Path -LiteralPath (Join-Path $p 'RGFX.EXE')) {
                $candidates.Add($p)
            }
        }
    }

    $seen = @{}
    $unique = @()
    foreach ($p in $candidates) {
        try {
            $full = [System.IO.Path]::GetFullPath($p)
        } catch {
            continue
        }
        $full = $full.TrimEnd('\')
        $key = $full.ToLowerInvariant()
        if (-not $seen.ContainsKey($key) -and (Test-Path -LiteralPath (Join-Path $full 'RGFX.EXE'))) {
            $seen[$key] = $true
            $unique += $full
        }
    }
    return @($unique)
}

function Resolve-RedguardGameDir {
    param([string]$GameDir = '')

    if ($GameDir) {
        $p = $GameDir.Trim().Trim('"').Trim("'")
        if ($p -and (Test-Path -LiteralPath $p -PathType Leaf)) { $p = Split-Path -Parent $p }
        if ((Test-Path -LiteralPath $p -PathType Container) -and (Test-Path -LiteralPath (Join-Path $p 'RGFX.EXE'))) {
            return [System.IO.Path]::GetFullPath($p)
        }
        throw "指定的目录不是有效的 Redguard 游戏目录：$GameDir"
    }

    $found = @(Get-RedguardGameDirs)
    if ($found.Count -eq 1) {
        return $found[0]
    }
    if ($found.Count -gt 1) {
        Write-Host "发现多个 Redguard 游戏目录："
        for ($i = 0; $i -lt $found.Count; $i++) {
            Write-Host ("  [{0}] {1}" -f ($i + 1), $found[$i])
        }
        $sel = Read-Host "请输入序号，或直接粘贴包含 RGFX.EXE 的游戏目录"
        if ($sel -match '^\s*\d+\s*$') {
            $idx = [int]$sel.Trim()
            if ($idx -ge 1 -and $idx -le $found.Count) {
                return $found[$idx - 1]
            }
        } else {
            $GameDir = $sel
        }
    } else {
        Write-Note "未能自动找到 Redguard 游戏目录。"
        $GameDir = Read-Host "请输入游戏目录（包含 RGFX.EXE 的文件夹）"
    }

    for ($attempt = 0; $attempt -lt 5; $attempt++) {
        if ($GameDir) {
            $p = $GameDir.Trim().Trim('"').Trim("'")
            if ($p -and (Test-Path -LiteralPath $p -PathType Leaf)) { $p = Split-Path -Parent $p }
            if ((Test-Path -LiteralPath $p -PathType Container) -and (Test-Path -LiteralPath (Join-Path $p 'RGFX.EXE'))) {
                return [System.IO.Path]::GetFullPath($p)
            }
        }
        $GameDir = Read-Host "目录无效。请重新输入包含 RGFX.EXE 的文件夹"
    }
    throw "未找到有效的 Redguard 游戏目录（需要包含 RGFX.EXE）。"
}

function Clear-ReadOnly {
    param([Parameter(Mandatory=$true)][string]$Path)
    if (Test-Path -LiteralPath $Path) {
        $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
        if ($null -ne $item -and $item.IsReadOnly) {
            $item.IsReadOnly = $false
        }
    }
}

function Restore-BackupFiles {
    param(
        [Parameter(Mandatory=$true)][string]$GameDir,
        [Parameter(Mandatory=$true)][string]$BackupDir
    )
    $bmPath = Join-Path $BackupDir 'backup_manifest.json'
    if (-not (Test-Path -LiteralPath $bmPath)) {
        throw "备份清单不存在：$bmPath"
    }
    $bm = Read-JsonFile $bmPath
    foreach ($entry in @($bm.files)) {
        $rel = [string]$entry.path
        $relWin = $rel -replace '/', '\'
        $src = Join-Path $BackupDir $relWin
        $dst = Join-Path $GameDir $relWin
        if (-not (Test-Path -LiteralPath $src)) {
            throw "备份文件缺失：$src"
        }
        if (Test-Path -LiteralPath $dst) {
            Clear-ReadOnly $dst
        }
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
    if ($patch.Length -lt 112) {
        throw "RTX 补丁文件损坏（太短）。"
    }
    $magic = @(0x52, 0x47, 0x52, 0x54, 0x58, 0x31, 0x00, 0x00)
    for ($i = 0; $i -lt 8; $i++) {
        if ($patch[$i] -ne $magic[$i]) {
            throw "RTX 补丁标识无效。"
        }
    }
    $version = [BitConverter]::ToUInt32($patch, 8)
    if ($version -ne 1) {
        throw "RTX 补丁版本不支持：$version"
    }
    $changeCount = [BitConverter]::ToUInt32($patch, 12)
    $origSize = [BitConverter]::ToUInt64($patch, 16)
    $prefixLen = [BitConverter]::ToUInt64($patch, 24)
    $finalSize = [BitConverter]::ToUInt64($patch, 32)
    $tailLen = [BitConverter]::ToUInt64($patch, 40)
    $origSha = ([BitConverter]::ToString($patch, 48, 32) -replace '-', '').ToLowerInvariant()
    $finalSha = ([BitConverter]::ToString($patch, 80, 32) -replace '-', '').ToLowerInvariant()
    if ($origSha -ne $ExpectedOriginalSha256.ToLowerInvariant()) {
        throw "RTX 补丁的原文件哈希与清单不一致。"
    }
    if ($finalSha -ne $ExpectedFinalSha256.ToLowerInvariant()) {
        throw "RTX 补丁的目标哈希与清单不一致。"
    }
    $rtxInfo = Get-Item -LiteralPath $RtxPath -Force
    if ($rtxInfo.Length -ne [int64]$origSize) {
        throw "ENGLISH.RTX 大小不符（期望 $origSize，实际 $($rtxInfo.Length)）。"
    }
    $currentSha = Get-Sha256 $RtxPath
    if ($currentSha -ne $ExpectedOriginalSha256.ToLowerInvariant()) {
        throw "ENGLISH.RTX 不是原始未修改版本，无法应用补丁。"
    }

    $fs = $null
    try {
        $fs = [System.IO.File]::Open($RtxPath, [System.IO.FileMode]::Open, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)
        $pos = 112
        for ($i = 0; $i -lt $changeCount; $i++) {
            if ($pos + 12 -gt $patch.Length) {
                throw "RTX 补丁数据不完整。"
            }
            $off = [BitConverter]::ToUInt64($patch, $pos)
            $pos += 8
            $len = [BitConverter]::ToUInt32($patch, $pos)
            $pos += 4
            if ($pos + $len -gt $patch.Length) {
                throw "RTX 补丁数据越界。"
            }
            $fs.Position = [int64]$off
            $fs.Write($patch, $pos, [int]$len)
            $pos += [int]$len
        }
        if (($pos + [int64]$tailLen) -ne $patch.Length) {
            throw "RTX 补丁尾部长度不符。"
        }
        $fs.SetLength([int64]$prefixLen)
        $fs.Position = [int64]$prefixLen
        $fs.Write($patch, $pos, [int]$tailLen)
        $fs.Flush()
    } finally {
        if ($null -ne $fs) {
            $fs.Dispose()
        }
    }

    $outInfo = Get-Item -LiteralPath $RtxPath -Force
    if ($outInfo.Length -ne [int64]$finalSize) {
        throw "打补丁后的 ENGLISH.RTX 大小不符。"
    }
    $outSha = Get-Sha256 $RtxPath
    if ($outSha -ne $ExpectedFinalSha256.ToLowerInvariant()) {
        throw "打补丁后的 ENGLISH.RTX 哈希不符。"
    }
}
