# Conventions

## Commands

- Sync the environment: `uv sync`.
- Lint: `uv run ruff check .`
- Format: `uv run ruff format .`
- Test: `uv run pytest`
- Lint the docs: `uv run pymarkdown scan AGENTS.md README.md context`
- Review art: `uv run watchpet preview`, then read `build/preview/sheet.png`.
- Verify on the watch: `uv run watchpet install`, then `uv run watchpet shot`.
- Test other settings with `install --set key=value`; it reinstalls from scratch.
- Show rim complications with `--demo`.
- Set `MSYS_NO_PATHCONV=1` before adb commands that use `/sdcard/...` paths in Git Bash.

## Code

- Keep lines at 120 characters or fewer.
- Never hand-edit `build/`; it is generated.
- Put throwaway probes, mockups and notes in `scratch/`.

## Pets

- Define a pet as one module in `src/watchpet/pets/` exporting `NAME`, `PALETTE` and
  `draw(c, s)`.
- Draw in design space: a 456 face with the pet centred on `canvas.ANCHOR`.
- Use `Body(lum)` for tintable skin and RGB tuples for fixed details.
- Branch on `State.kind`, `energy`, `tier` and `t`; never on clip names.
- Use the same `Body` colour for eyelids as the skin under them.
- Keep every frame inside the face, with both layers non-empty.
- Reuse `parts.py` features before writing new ones.

## Watch face

- Generate WFF expressions only in `mood.py`, using the subset `mood.evaluate` understands.
- Register new Fitbit providers in `mood.FITBIT`.
- Keep complication slots to 8 or fewer in total.
- Keep a rim slot's bounds tight to its arc.
- Keep tap targets single-layer.
