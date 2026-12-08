# 一键创建 8 个 Issue（需要 GitHub CLI 并已 gh auth login）
# 用法：在仓库根目录执行  .\tools\create_issues.ps1

$ErrorActionPreference = 'Stop'
$repo = '1216408730/-'
$root = Split-Path -Parent $PSScriptRoot
$issueDir = Join-Path $root 'issues'

$items = @(
    @{ file = '01_设备离线时应禁止远程开关.txt';  title = '设备离线时应禁止远程开关';  label = 'bug' },
    @{ file = '02_新增设备时校验房间归属.txt';    title = '新增设备时校验房间归属';    label = 'bug' },
    @{ file = '03_统一近7天为自然日口径.txt';     title = '统一"近 7 天"为自然日口径'; label = 'bug' },
    @{ file = '04_分时电价按峰谷平计算.txt';      title = '分时电价按峰谷平计算';      label = 'enhancement' },
    @{ file = '05_异常用电阈值定为日均1.6倍.txt'; title = '异常用电阈值定为日均 1.6 倍'; label = 'enhancement' },
    @{ file = '06_优化建议数量过多需收敛.txt';    title = '优化建议数量过多需收敛';    label = 'bug' },
    @{ file = '07_start.bat在中文路径下卡死.txt'; title = 'start.bat 在中文路径下卡死'; label = 'bug' },
    @{ file = '08_报告需补充UML图.txt';           title = '报告需补充 UML 图';         label = 'documentation' }
)

foreach ($item in $items) {
    $path = Join-Path $issueDir $item.file
    if (-not (Test-Path $path)) {
        Write-Warning "跳过（文件不存在）：$path"
        continue
    }
    Write-Host "创建 Issue：$($item.title)" -ForegroundColor Cyan
    gh issue create --repo $repo --title $item.title --body-file $path --label $item.label
}

Write-Host "`n完成。可执行 gh issue list --repo $repo 查看。" -ForegroundColor Green
