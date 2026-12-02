#!/usr/bin/env sh
# Link this workspace to an engine-turin checkout for its workflow skills
# (macOS/Linux; on Windows use link_engine_turin.ps1). Creates local links,
# ignored by git:
#   .agents        -> <engine-turin>/agentic/.agents
#   .claude/skills -> <engine-turin>/agentic/.agents/skills
# The turin package is wired in pyproject.toml (path ../engine-turin); run
# `uv sync` afterwards.
#
# Usage:  scripts/link_engine_turin.sh [engine-turin path]
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
et="$(cd "${1:-$root/../engine-turin}" && pwd)"
agents="$et/agentic/.agents"
[ -d "$agents/skills" ] || { echo "Skills not found under $agents" >&2; exit 1; }
mkdir -p "$root/.claude"

link() {
    if [ -L "$1" ]; then rm "$1"; elif [ -e "$1" ]; then
        echo "$1 exists and is not a link; move it aside before linking." >&2; exit 1
    fi
    ln -s "$2" "$1"
    echo "Linked $1 -> $2"
}

link "$root/.agents" "$agents"
link "$root/.claude/skills" "$agents/skills"
