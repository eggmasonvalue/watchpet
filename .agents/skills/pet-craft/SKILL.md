---
name: pet-craft
description: Design, build, or rework Watch Pet characters, 4-tier diegetic celebrations, and AMOLED colorways. Use when prototyping pet concepts, adding or editing modules in src/watchpet/pets/, or curating PALETTE colorways.
---

# Pet Craft

Workflow and craft rules for code-drawn pets in `src/watchpet/pets/` that read unmistakably in both
`4×` supersampled `vector` and `114×114` `pixel` styles on a pure-black AMOLED watch face.

## Workflow

1. **Choose the canonical silhouette and energy tell.**
   Pick the camera angle where the subject's defining landmarks separate cleanly on a `114×114`
   grid (e.g. full side profile for ground-effect aero, 15°-off-nose with non-colinear depth for a
   leaning bike, cushioned flat base for soft spirits). Map `idle0..4` to a physical gauge native
   to the subject (posture, lean angle, RPM, flame wave, percolation, canopy bloom) rather than a
   uniform scale factor.
   *Done when:* every state (`asleep`, `ambient`, `idle0..4`, `exercise`, `react`, `cheer1..4`) has
   a distinct physical pose and landmark list before drawing code is written.

2. **Build geometry in design space with shared primitives.**
   Compose from `src/watchpet/parts.py` (`shape`, `shadow`, `glow`, `ring_poly`, `eyes` /
   `visor_eyes`, `mouth`, `body_lum`, `vigor`) inside `src/watchpet/pets/<name>.py`, or stage
   exploratory batches in `scratch/` first when comparing multiple concepts.
   *Done when:* `body` uses only `Body(lum)` greys, `detail` carries fixed accents/eyes, and every
   frame across `t in (0.0, 0.25, 0.5, 0.75)` lands inside design-space `x in 104..352`,
   `y in 133..344` (face-space `20..436 × 36..388`).

3. **Curate 8 AMOLED colorways and slot into rotation.**
   Define `PALETTE` with 8 zero-filler entries (`"#skin"` or `("#skin", "#accent")`) authentic to
   the subject, and place `NAME` into `ROTATION` in `src/watchpet/pets/__init__.py` between
   contrasting genres.
   *Done when:* every colorway satisfies perceptual tone order (`track < owe < fill < ink`), hue
   fidelity (`< 5°`), and `>= 28°` reward separation in `tests/test_rim.py`.

4. **Verify contract, previews, and build.**
   Run `uv run pytest`, `uv run watchpet preview --pet <name>`, and `uv run watchpet build` (plus
   `ruff` and `pymarkdown`). Validate bounds and escalation mathematically and via `pytest`
   `getbbox()` / channel-diff assertions; leave visual review of generated PNGs/GIFs in
   `build/preview/` to the user.
   *Done when:* all tests, lints, preview renders, and `wff-validator.jar` pass with zero warnings.

## Stage & Layer Geometry

- **Design-to-face mapping:** With default `Placement(scale=1.6, y=230)` around
  `ANCHOR = (228, 250)`, face coordinates equal `(228 + (x - 228) * 1.6, 230 + (y - 250) * 1.6)`.
  Keep design `x in 104..352` and `y in 133..344`, grounding subjects around `y = 304..316` so
  headroom clears the top need bar and shadows clear the `6` o'clock clock.
- **`glow()` footprint:** `parts.glow(c, x, y, rx, ry, k)` expands outer bands to **`1.64 × rx`**
  and **`1.64 × ry`** on the `body` layer. Budget `1.64×` into `rx, ry` so halos stay inside the
  stage box.
- **3-value volumetric shading:** Layer `Body(lum * 0.72)` silhouette shadow → offset `Body(lum)`
  lit mass → crisp `WHITE` or `Body(1.0)` specular highlight. Wrap main silhouettes in
  `parts.shape(c, pts, col)` so `pixel` mode gains a `1px` `INK` outline automatically while
  `vector` stays smooth.
- **3D tilt and roll:** When rotating a rigid subject in the screen plane by `phi`, project its
  depth extrusion along a vector non-colinear with the tilt axis so 3D volume survives steep angles.
- **Eyelid occlusion:** Pass the exact underlying `Body` or core `Color` as `lid` to `eyes()` /
  `visor_eyes()` so droopy and half-closed lids match the skin after hardware multiply tinting.

## Motion & Zero-Pop Loops

- **Integer harmonics:** Looping clips (`20` frames; `asleep` `30` frames) sample
  `t = i / frames` over `[0, 1)`. Drive every periodic wave with integer cycle counts
  `sin(TAU * (t * k + offset))` (`k in {1, 2, 3}`) so frame `n - 1 -> 0` wraps seamlessly.
- **Zero-pop particle envelopes:** Wrap transient particles (sparks, sakura, steam, sweat,
  champagne, fireworks) via `ph = (t * k + seed) % 1.0` and scale radius/alpha by
  `env = math.sin(math.pi * ph)` so particles fade in from `0` at birth and vanish to `0` at `1.0`.
- **Palette-Locked energy:** Colour subject-emitted energy (coal beds, sparks, shockwaves, vapour,
  plasma) with `Body(lum)` plus incandescent `WHITE` / `GOLD` cores so effects take on today's
  colorway rather than clashing with fixed hues.

## Diegetic 4-Tier Escalation (`cheer1..4`)

Escalate qualitatively across milestones (`100% / 125% / 150% / 200%`) using phenomena native to
the subject's physical world:

- **Tier 1 (`100%` — Payoff):** Signature completion act (espresso crema eruption, chequered flag,
  clean net swish, kindled hearth roar).
- **Tier 2 (`125%` — Overflow):** Secondary companion or kinetic phenomenon joins (*Dango Trio*
  wave, helical fire vortex, donut burnout plume, shattered backboard).
- **Tier 3 (`150%` — Atmosphere):** Stage-wide environmental shift (swirling *Hanami* sakura
  breeze, starfire shimmer rings, Parc Fermé `P1` bollard + champagne).
- **Tier 4 (`200%` — Apotheosis):** Mythic or championship transformation (*Kagami-Mochi* festival
  lanterns + *daidai*, *Phoenix Hearth* flame-wings, night-GP floodlights + sky fireworks).

## AMOLED Colorways (`PALETTE`)

- **Gamut-cusp vibrancy:** Pick chromatic `skin` hexes near each hue's natural sRGB chroma peak on
  `#000000` OLED rather than uniform pastel lightness:
  - Crimsons / Cobalts / Violets: `OKLCH L ≈ 0.62–0.68`, `C >= 0.18`
  - Oranges / Emeralds / Teals / Cyans: `OKLCH L ≈ 0.70–0.78`, `C >= 0.13`
  - Golds / Yellows: `OKLCH L ≈ 0.84–0.90`, `C >= 0.14`
- **Neutral/metallic liveries:** Whenever `skin` is low-chroma (`C < 0.045`: brushed silver,
  aluminium, *washi* white, ivory), write a two-tuple `("#skin", "#accent")` with a vivid chromatic
  `accent` (e.g. `("#dce3ee", "#00d2be")`). `Tones.of` keeps the pet body crisp neutral and
  promotes `accent` onto the rim's `fill`, `owe`, `track`, and `icon` tones.
- **Chromatic two-tone liveries:** Use `("#skin", "#accent")` when a subject has an iconic pairing
  (e.g. Rosso Corsa + Modena Yellow, Showtime Gold + Forum Violet); `skin` drives the pet and need
  bar while `accent` tints the six utility icons, leaving `reward` reserved for `100%+` milestones.
- **RGBA diff pitfall in tests:** `PIL.ImageChops.difference(a, b)` sets `alpha = 0` wherever both
  frames are opaque (`255`), making `diff.getbbox()` return `None`. Check per-channel boxes via
  `any(ch.getbbox() for ch in diff.split())`.
