#requires -Version 5.1
param(
    [string]$GameDir = '',
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'redguard_ui_common.ps1')

$manifestPath = Join-Path $PSScriptRoot 'manifest.json'

function Exit-WithError {
    param([string]$Message)
    Write-Err ("错误：" + $Message)
    exit 1
}

$backupDir = $null
$markerPath = $null
$installing = $false
$backupWritten = $false
$targets = @()
$manifest = $null

try {
    if (-not (Test-Path -LiteralPath $manifestPath)) {
        throw "找不到 manifest.json。"
    }
    $manifest = Read-JsonFile $manifestPath

    Write-Host "=================================================="
    Write-Host ("  Redguard Steam 中文汉化补丁 v{0}" -f $manifest.version)
    Write-Host "=================================================="
    Write-Host ""

    $GameDir = Resolve-RedguardGameDir -GameDir $GameDir
    Write-Host ("游戏目录：{0}" -f $GameDir)

    $markerPath = Join-Path $GameDir ([string]$manifest.marker_file)
    if (Test-Path -LiteralPath $markerPath) {
        throw "该目录已安装本补丁。请先运行 uninstall.bat 卸载，再重新安装。"
    }

    # Refuse GOG and unknown builds before creating a backup or touching any
    # game file.  Steam uses RG.EXE, not the GOG Glide RGFX.EXE.
    $rgSpec = $manifest.original_rg_exe
    if ($null -eq $rgSpec) {
        throw "安装包 manifest.json 缺少 original_rg_exe 版本信息。"
    }
    $rgRel = [string]$rgSpec.path
    if (-not $rgRel) { $rgRel = 'RG.EXE' }
    $rgPath = Join-Path $GameDir ($rgRel -replace '/', '\')
    $gogHint = ''
    if (Test-Path -LiteralPath (Join-Path $GameDir 'RGFX.EXE') -PathType Leaf) {
        $gogHint = "`r`n检测到 RGFX.EXE：GOG Glide 版与本 Steam 补丁不兼容，请改用 GOG 专用安装器。"
    }
    if (-not (Test-Path -LiteralPath $rgPath -PathType Leaf)) {
        throw ("找不到 Steam 版 RG.EXE：{0}{1}" -f $rgPath, $gogHint)
    }
    $rgInfo = Get-Item -LiteralPath $rgPath -Force
    $rgSha = Get-Sha256 $rgPath
    $allowedRgSha = @($rgSpec.sha256 | ForEach-Object { ([string]$_).ToLowerInvariant() })
    if ($allowedRgSha.Count -eq 0) {
        throw "安装包 manifest.json 未提供受支持的 RG.EXE 原版哈希。"
    }
    if (($allowedRgSha -notcontains $rgSha) -or ($rgInfo.Length -ne [int64]$rgSpec.size)) {
        throw ("RG.EXE 的版本不受本补丁支持。`r`n本补丁只支持干净的 Steam 软件渲染原版 RG.EXE；GOG Glide 版 RGFX.EXE 不受支持。`r`n支持的原版 SHA-256：{0}`r`n支持的原版大小：{1}`r`n实际 SHA-256：{2}`r`n实际大小：{3}{4}`r`n如果目录曾安装旧版汉化，请先恢复 Steam 英文原版再安装。`r`n安装器已在创建备份或写入任何文件之前停止。" -f ($allowedRgSha -join ', '), $rgSpec.size, $rgSha, $rgInfo.Length, $gogHint)
    }

    # Other Steam baseline files are also checked before any write.
    foreach ($spec in @($manifest.original_files)) {
        $rel = [string]$spec.path
        $checkPath = Join-Path $GameDir ($rel -replace '/', '\')
        if (-not (Test-Path -LiteralPath $checkPath -PathType Leaf)) {
            throw "游戏目录中找不到原版文件：$rel"
        }
        $info = Get-Item -LiteralPath $checkPath -Force
        if ($info.Length -ne [int64]$spec.size -or (Get-Sha256 $checkPath) -ne ([string]$spec.sha256).ToLowerInvariant()) {
            throw ("原版文件哈希/大小不受支持：{0}。`r`n本 Steam 补丁只适用于 manifest 记录的干净基线。" -f $rel)
        }
    }

    $rtx = $manifest.rtx
    $rtxPath = Join-Path $GameDir ([string]$rtx.path)
    if (-not (Test-Path -LiteralPath $rtxPath -PathType Leaf)) {
        throw "找不到 ENGLISH.RTX：$rtxPath"
    }
    $rtxSha = Get-Sha256 $rtxPath
    if ($rtxSha -eq ([string]$rtx.final_sha256).ToLowerInvariant()) {
        throw "ENGLISH.RTX 已经是打过 RTX 补丁的版本，但未找到安装记录。请确认游戏状态后再安装。"
    }
    if ($rtxSha -ne ([string]$rtx.original_sha256).ToLowerInvariant()) {
        throw ("ENGLISH.RTX 的版本不受本补丁支持。`r`n期望 SHA-256：{0}`r`n实际 SHA-256：{1}" -f $rtx.original_sha256, $rtxSha)
    }

    $payload = @($manifest.payload)
    if ($payload.Count -eq 0) {
        throw "manifest.json 中的 payload 为空。"
    }

    foreach ($entry in $payload) {
        $rel = [string]$entry.path
        $relWin = $rel -replace '/', '\'
        $src = Join-Path (Join-Path $PSScriptRoot 'payload') $relWin
        $dst = Join-Path $GameDir $relWin
        if (-not (Test-Path -LiteralPath $src -PathType Leaf)) {
            throw "安装包内容缺失：payload\$rel"
        }
        if (-not (Test-Path -LiteralPath $dst -PathType Leaf)) {
            throw "游戏目录中找不到待替换文件：$rel"
        }
        $info = Get-Item -LiteralPath $src -Force
        if ($info.Length -ne [int64]$entry.size) {
            throw "安装包文件大小不符：payload\$rel"
        }
        $sha = Get-Sha256 $src
        if ($sha -ne ([string]$entry.sha256).ToLowerInvariant()) {
            throw "安装包文件校验失败：payload\$rel"
        }
        $targets += [pscustomobject]@{
            Path = $rel
            Source = $src
            PackageSize = [int64]$entry.size
            PackageSha256 = $sha
            IsRtx = $false
        }
    }

    $targets += [pscustomobject]@{
        Path = [string]$rtx.path
        Source = $null
        PackageSize = [int64]$rtx.final_size
        PackageSha256 = ([string]$rtx.final_sha256).ToLowerInvariant()
        IsRtx = $true
    }

    $patchRel = ([string]$rtx.patch) -replace '/', '\'
    $patchPath = Join-Path $PSScriptRoot $patchRel
    if (-not (Test-Path -LiteralPath $patchPath -PathType Leaf)) {
        throw "安装包内容缺失：$($rtx.patch)"
    }
    $patchInfo = Get-Item -LiteralPath $patchPath -Force
    if ($patchInfo.Length -ne [int64]$rtx.patch_size) {
        throw "RTX 补丁文件大小不符。"
    }
    if ((Get-Sha256 $patchPath) -ne ([string]$rtx.patch_sha256).ToLowerInvariant()) {
        throw "RTX 补丁文件校验失败。"
    }

    # Free-space check for the rollback copy.
    $totalSize = [int64]0
    foreach ($t in $targets) {
        $p = Join-Path $GameDir (([string]$t.Path) -replace '/', '\')
        $totalSize += (Get-Item -LiteralPath $p -Force).Length
    }
    $driveName = [System.IO.Path]::GetPathRoot($GameDir).Substring(0, 1)
    $drive = Get-PSDrive -Name $driveName -ErrorAction SilentlyContinue
    if ($null -ne $drive -and $null -ne $drive.Free -and $drive.Free -lt ($totalSize + 100MB)) {
        throw "磁盘空间不足，无法创建回滚备份。至少需要约 $([math]::Ceiling(($totalSize + 100MB) / 1MB)) MB 空闲空间。"
    }

    Write-Host ""
    Write-Host "将安装以下文件："
    foreach ($t in $targets) {
        Write-Host ("  {0}" -f $t.Path)
    }
    Write-Host ""

    if (-not $Force) {
        $answer = Read-Host "输入 Y 并回车开始安装（其他输入取消）"
        if ($answer -notmatch '^(?i)y(es)?$') {
            Write-Note "已取消安装。"
            exit 0
        }
    }

    # Create a timestamped backup folder inside the game directory.
    $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
    $baseName = ([string]$manifest.backup_prefix) + $stamp
    $backupName = $baseName
    $n = 2
    while (Test-Path -LiteralPath (Join-Path $GameDir $backupName)) {
        $backupName = "${baseName}_$n"
        $n++
    }
    $backupDir = Join-Path $GameDir $backupName
    $null = New-Item -ItemType Directory -Path $backupDir

    $backupEntries = @()
    foreach ($t in $targets) {
        $relWin = ([string]$t.Path) -replace '/', '\'
        $originalPath = Join-Path $GameDir $relWin
        $backupPath = Join-Path $backupDir $relWin
        $parent = Split-Path -Parent $backupPath
        if ($parent -and (-not (Test-Path -LiteralPath $parent))) {
            $null = New-Item -ItemType Directory -Force -Path $parent
        }
        if ($t.IsRtx) {
            $origSha = $rtxSha
        } else {
            $origSha = Get-Sha256 $originalPath
        }
        $origInfo = Get-Item -LiteralPath $originalPath -Force
        Copy-Item -LiteralPath $originalPath -Destination $backupPath -Force
        $backupEntries += [pscustomobject]@{
            path = [string]$t.Path
            size = [int64]$origInfo.Length
            sha256 = $origSha
        }
    }

    $bm = [ordered]@{
        name = [string]$manifest.name
        version = [string]$manifest.version
        created_at = (Get-Date).ToString('s')
        files = @($backupEntries)
    }
    $bmJson = $bm | ConvertTo-Json -Depth 6
    [System.IO.File]::WriteAllText((Join-Path $backupDir 'backup_manifest.json'), $bmJson, [System.Text.UTF8Encoding]::new($true))
    $backupWritten = $true

    Write-Info "备份完成：$backupDir"

    $installing = $true

    # Copy payload files (RG.EXE, fonts, title/map, MENU/KEYS), then patch ENGLISH.RTX.
    foreach ($t in $targets) {
        if ($t.IsRtx) {
            continue
        }
        $relWin = ([string]$t.Path) -replace '/', '\'
        $dst = Join-Path $GameDir $relWin
        Clear-ReadOnly $dst
        Copy-Item -LiteralPath $t.Source -Destination $dst -Force
    }

    Clear-ReadOnly $rtxPath
    Invoke-RtxPatch -RtxPath $rtxPath -PatchPath $patchPath `
        -ExpectedOriginalSha256 ([string]$rtx.original_sha256) `
        -ExpectedFinalSha256 ([string]$rtx.final_sha256)

    # Verify installed files.
    foreach ($t in $targets) {
        $relWin = ([string]$t.Path) -replace '/', '\'
        $dst = Join-Path $GameDir $relWin
        if (-not (Test-Path -LiteralPath $dst -PathType Leaf)) {
            throw "安装后缺少文件：$($t.Path)"
        }
        $info = Get-Item -LiteralPath $dst -Force
        if ($info.Length -ne [int64]$t.PackageSize) {
            throw "安装后文件大小不符：$($t.Path)"
        }
        if ((Get-Sha256 $dst) -ne $t.PackageSha256) {
            throw "安装后文件哈希不符：$($t.Path)"
        }
    }

    $installedFiles = @()
    foreach ($entry in $payload) {
        $installedFiles += [pscustomobject]@{
            path = [string]$entry.path
            sha256 = ([string]$entry.sha256).ToLowerInvariant()
        }
    }
    $marker = [ordered]@{
        name = [string]$manifest.name
        version = [string]$manifest.version
        installed_at = (Get-Date).ToString('s')
        backup_directory = $backupName
        rg_original_sha256 = $rgSha
        rtx_original_sha256 = ([string]$rtx.original_sha256).ToLowerInvariant()
        rtx_final_sha256 = ([string]$rtx.final_sha256).ToLowerInvariant()
        files = @($installedFiles)
    }
    $markerJson = $marker | ConvertTo-Json -Depth 6
    [System.IO.File]::WriteAllText($markerPath, $markerJson, [System.Text.UTF8Encoding]::new($true))

    Write-Ok "安装完成。"
    Write-Host ("回滚备份：{0}" -f $backupDir)
    Write-Host "请保留此备份，直到确认游戏运行正常。"
    Write-Host "卸载请运行 uninstall.bat 或 uninstall_redguard_ui.ps1。"
    exit 0
} catch {
    Write-Err ("安装失败：" + $_.Exception.Message)
    if ($installing -and $backupDir -and $backupWritten) {
        Write-Note "正在尝试自动回滚..."
        try {
            Restore-BackupFiles -GameDir $GameDir -BackupDir $backupDir
            if ($markerPath -and (Test-Path -LiteralPath $markerPath)) {
                Remove-Item -LiteralPath $markerPath -Force
            }
            Write-Note "已恢复到安装前状态。"
        } catch {
            Write-Err ("自动回滚失败，请保留并检查备份目录：" + $backupDir)
            Write-Err ("回滚错误：" + $_.Exception.Message)
        }
    }
    exit 1
}
