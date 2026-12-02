@../engine-turin/agentic/AGENTS.md

## Workspace notes

- **engine-turin provides the tooling.** The workflow skills and the `turin`
  package come from the engine-turin checkout at `../engine-turin`; this
  workspace holds the model drafts, data and evidence only. When the workspace
  was created, engine-turin was on `main at cb4c454`. Keep it on a branch whose
  `turin` package and skills match the drafts; switching branches changes both
  under the drafts.
- **Paths.** Skills say "from `agentic`" or write `drafts/...`; in this
  workspace that means the workspace root. `.agents` is a local link to
  engine-turin's `agentic/.agents`, so `.agents/skills/...` paths work from
  here. Engine files the skills cite (for example `src/turin/core.py`) are
  under the engine-turin checkout. `drafts/current` is a local link to the
  active draft; resolve it before reading or writing.
- **Drafts.** Each draft is a hybrid model directory, which the kernel and
  skills call a "workspace" (`turin.main <workspace> ...`, `--workspace`): pass
  the draft directory, such as `drafts/current`, not this repository's root.
  It holds one `config.toml`, `model/` (`reactions.py`, `pipelines.py`,
  `heuristics.py`, `custom.py`, `extensions/__init__.py`) and prepared tables
  in `constraints/<pipeline>/`; outputs default to `results/` (ignored by git).
- **Draft commands.** From the workspace root: `scripts/create_draft <name>`
  and `scripts/load_draft <name>` on Linux/WSL/macOS; on Windows use
  `.\scripts\create_draft.ps1 <name>` and `.\scripts\load_draft.ps1 <name>`
  (the bash scripts' `ln -s` makes a copy instead of a link under Git Bash).
- **Skills not listed?** Run `scripts/link_engine_turin.sh` (Linux/WSL/macOS)
  or `scripts/link_engine_turin.ps1` (Windows) once per clone; it recreates
  `.agents` and `.claude/skills`. Edit skills in engine-turin, not through the
  links.
- **Python.** Run Python and tools through `uv run --frozen`, for example
  `uv run --frozen python -m turin.main drafts/current simulate --seed 7`. Do
  not activate `.venv` or rely on a bare `python` on `PATH`; the system Python
  lacks `turin`. `uv sync` installs `turin` editable from engine-turin;
  third-party versions are pinned in `pyproject.toml`. Import from `turin`:
  `turin_kernel` is a deprecated alias that warns on import.
