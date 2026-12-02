# Link this workspace to an engine-turin checkout for its workflow skills.
#
# Creates two local junctions (ignored by git; run once per clone):
#   .agents        -> <engine-turin>\agentic\.agents
#   .claude\skills -> <engine-turin>\agentic\.agents\skills
# The turin package is wired in pyproject.toml (path ../engine-turin);
# run `uv sync` afterwards. Junctions need no administrator rights.
#
# Usage:  powershell -File scripts/link_engine_turin.ps1 [engine-turin path]
#         (default: the engine-turin directory next to this workspace)

param([string]$EngineTurin)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if (-not $EngineTurin) { $EngineTurin = Join-Path (Split-Path $root -Parent) 'engine-turin' }
$agents = Join-Path (Resolve-Path $EngineTurin).Path 'agentic\.agents'
if (-not (Test-Path (Join-Path $agents 'skills'))) { throw "Skills not found under $agents" }
New-Item -ItemType Directory -Path (Join-Path $root '.claude') -Force | Out-Null

function New-WorkspaceLink([string]$Link, [string]$Target) {
    if (Test-Path $Link) {
        $item = Get-Item $Link -Force
        if ($item.LinkType -notin @('Junction', 'SymbolicLink')) {
            throw "$Link exists and is not a link; move it aside before linking."
        }
        if ($item.Target -eq $Target) { Write-Output "Already linked: $Link -> $Target"; return }
        cmd /c rmdir "$Link"
    }
    New-Item -ItemType Junction -Path $Link -Target $Target | Out-Null
    Write-Output "Linked $Link -> $Target"
}

New-WorkspaceLink (Join-Path $root '.agents') $agents
New-WorkspaceLink (Join-Path $root '.claude\skills') (Join-Path $agents 'skills')
