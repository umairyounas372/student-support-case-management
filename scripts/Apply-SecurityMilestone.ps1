param(
    [Parameter(Mandatory=$true)][ValidateSet(1,2,3,4)][int]$Milestone,
    [string]$Destination = 'D:\Umair\Student Support Case Management System',
    [switch]$Stage
)
$ErrorActionPreference = 'Stop'
$sourceRoot = Split-Path -Parent $PSScriptRoot
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'security-milestones.json') -Raw | ConvertFrom-Json
$selected = $manifest.PSObject.Properties[[string]$Milestone].Value
if (!(Test-Path -LiteralPath $Destination -PathType Container)) { throw 'Destination project does not exist.' }
$destinationRoot = (Resolve-Path -LiteralPath $Destination).Path
if ($destinationRoot -eq $sourceRoot) { throw 'Use the copied active project as destination.' }
if (!(Test-Path -LiteralPath (Join-Path $destinationRoot 'backend\wsgi.py'))) { throw 'Unexpected destination project.' }
$files = @($selected.files)
foreach ($file in $files) {
    if ($file -match '\.pdf$|\.\.' -or [System.IO.Path]::IsPathRooted($file)) { throw 'Unsafe update manifest path.' }
    if (!(Test-Path -LiteralPath (Join-Path $sourceRoot $file) -PathType Leaf)) { throw "Update file missing: $file" }
}
if ($Stage) {
    $alreadyStaged = @(git -C $destinationRoot diff --cached --name-only)
    if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect destination Git index.' }
    if ($alreadyStaged.Count) { throw 'Review/commit or unstage existing staged changes before applying another milestone.' }
}
foreach ($file in $files) {
    $targetFile = Join-Path $destinationRoot $file
    New-Item -ItemType Directory -Path (Split-Path -Parent $targetFile) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $sourceRoot $file) -Destination $targetFile
}
if ($Stage) {
    git -C $destinationRoot add -- $files
    if ($LASTEXITCODE -ne 0) { throw 'Staging failed; inspect git status before continuing.' }
    git -C $destinationRoot diff --cached --check
    if ($LASTEXITCODE -ne 0) { throw 'Staged formatting check failed; inspect before committing.' }
    git -C $destinationRoot diff --cached --stat
}
Write-Output "Milestone $Milestone copied ($($files.Count) files): $($selected.title)"
Write-Output 'No commit or push was performed. Review staged files before committing.'
