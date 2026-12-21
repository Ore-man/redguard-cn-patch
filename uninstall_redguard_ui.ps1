#requires -Version 5.1
param(
    [string]$GameDir = '',
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'redguard_ui_common.ps1')

$manifestPath = Join-Path $PSScriptRoot 'manifest.json'

try {
    if (-not (Test-Path -LiteralPath $manifestPath)) {
        throw "找不到 manifest.json。"
    }
    $manifest = Read-JsonFile $manifestPath
    $GameDir = Resolve-RedguardGameDir -GameDir $GameDir

    $markerPath = Join-Path $GameDir ([string]$manifest.marker_file)
    if (-not (Test-Path -LiteralPath $markerPath -PathType Leaf)) {
        throw "该目录中没有找到 Redguard 中文 UI 补丁的安装记录。"
    }
    $marker = Read-JsonFile $markerPath
    $backupName = [string]$marker.backup_directory
    if (-not $backupName) {
        throw "安装记录缺少备份目录信息。"
    }
    if ($backupName -match '[\\/]' -or $backupName -notmatch '^Redguard_UI_CN_backup_[0-9A-Za-z_]+$') {
        throw "安装记录中的备份目录名无效。"
    }
    $backupDir = Join-Path $GameDir $backupName
    if (-not (Test-Path -LiteralPath (Join-Path $backupDir 'backup_manifest.json') -PathType Leaf)) {
        throw "找不到备份目录或备份清单：$backupDir"
    }

    Write-Host "=================================================="
    Write-Host ("  Redguard 中文 UI 补丁 v{0} - 卸载" -f $manifest.version)
    Write-Host "=================================================="
    Write-Host ("游戏目录：{0}" -f $GameDir)
    Write-Host ("回滚备份：{0}" -f $backupDir)
    Write-Host ""

    if (-not $Force) {
        Write-Note "卸载会把 RGFX.EXE、ENGLISH.RTX、字体、地图、MENU.INI、KEYS.INI 还原到安装前的版本。"
        Write-Note "安装后对 MENU.INI / KEYS.INI 所做的设置和按键修改也会被还原。"
        $answer = Read-Host "输入 Y 并回车开始卸载（其他输入取消）"
        if ($answer -notmatch '^(?i)y(es)?$') {
            Write-Note "已取消卸载。"
            exit 0
        }
    }

    $bm = Read-JsonFile (Join-Path $backupDir 'backup_manifest.json')
    foreach ($entry in @($bm.files)) {
        $relWin = ([string]$entry.path) -replace '/', '\'
        $src = Join-Path $backupDir $relWin
        if (-not (Test-Path -LiteralPath $src -PathType Leaf)) {
            throw "备份文件缺失：$src。为避免进一步破坏，卸载已中止。"
        }
        $info = Get-Item -LiteralPath $src -Force
        if ($info.Length -ne [int64]$entry.size) {
            throw "备份文件大小不符：$($entry.path)。为避免进一步破坏，卸载已中止。"
        }
        if ((Get-Sha256 $src) -ne ([string]$entry.sha256).ToLowerInvariant()) {
            throw "备份文件哈希不符：$($entry.path)。为避免进一步破坏，卸载已中止。"
        }
    }

    Restore-BackupFiles -GameDir $GameDir -BackupDir $backupDir

    # Verify the restored files match the recorded pre-install hashes.
    foreach ($entry in @($bm.files)) {
        $relWin = ([string]$entry.path) -replace '/', '\'
        $dst = Join-Path $GameDir $relWin
        if (-not (Test-Path -LiteralPath $dst -PathType Leaf)) {
            throw "还原后缺少文件：$($entry.path)"
        }
        if ((Get-Sha256 $dst) -ne ([string]$entry.sha256).ToLowerInvariant()) {
            throw "还原后文件校验失败：$($entry.path)"
        }
    }

    Remove-Item -LiteralPath $markerPath -Force

    Write-Ok "卸载完成，已还原到安装前版本。"
    Write-Host "备份仍保留在：$backupDir"
    Write-Host "确认无误后可手动删除该备份文件夹。"
    exit 0
} catch {
    Write-Err ("卸载失败：" + $_.Exception.Message)
    exit 1
}
