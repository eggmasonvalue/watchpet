# Conventions

## Commands

- Sync the environment: `uv sync`.
- Lint: `uv run ruff check .`
- Format: `uv run ruff format .`
- Test: `uv run pytest`
- Lint the docs: `uv run pymarkdown scan AGENTS.md README.md context .pi/skills`
- Review art: `uv run watchpet preview [--pet NAME]`, then read `build/preview/sheet.png`.
- Verify on the watch: `uv run watchpet install`, then `uv run watchpet shot`.
- Test other settings with `install --set key=value`; it reinstalls from scratch.
- Regenerate bundled fonts: `uv run --with fonttools python tools/fonts.py`.
- Regenerate README GIFs: `uv run python tools/readme_gifs.py`.
- Measure battery: `uv run python tools/glance.py` on the old and the new build.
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
- Make celebrations diegetic to the pet, with distinct beats per tier and seamless periodic loops.
- Reuse `parts.py` features before writing new ones.

## Watch face

- Generate WFF expressions only in `mood.py` (mood), `tones.py` (colour) and `rim.py` (layout),
  using functions `mood.evaluate` understands.
- Register new Fitbit providers in `mood.FITBIT`.
- Keep complication slots to 8 or fewer in total.
- Keep a utility slot's bounds tight to its labels in both styles.
- Draw rim parts in white and tint them.
- Add an icon to `rim.ICONS` and `rim.PIXEL_ICONS` together, then regenerate the fonts.
- Keep pixel-style text and sprites on whole pixels: text at multiples of 8, rotations of exactly 90°.
- Draw pixel-style text and icons with `rim.outlined`.
- Keep tap targets single-layer.
- Read the time of day through `mood.MINUTES`; never use per-second sources such as `[SECONDS_IN_DAY]`.
- Loop only celebrations; play other clips as a burst (`face.BURST`).
- Colour parts with `tones.tone(pet, name)`; add new tones as `Tones` fields.
