param(
    [string]$Name
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($Name)) {
    throw 'Usage: .\scripts\create_draft.ps1 <name>'
}

$draftsPath = Join-Path -Path (Get-Location).Path -ChildPath 'drafts'
$draftPath = Join-Path -Path $draftsPath -ChildPath $Name
$currentPath = Join-Path -Path $draftsPath -ChildPath 'current'

New-Item -ItemType Directory -Path $draftPath -Force | Out-Null

$existingCurrent = Get-Item -LiteralPath $currentPath -Force -ErrorAction SilentlyContinue
if ($null -ne $existingCurrent) {
    Remove-Item -LiteralPath $currentPath -Force
}

New-Item -ItemType Junction -Path $currentPath -Target $draftPath | Out-Null
