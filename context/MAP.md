# Map

Where things live and how data flows. Code is the source of truth for behaviour.

## Layout

| Path | Role |
|---|---|
| `config/watchpet.toml` | Build-time tuning: waking window, layout, mood thresholds, metrics |
| `src/watchpet/config.py` | Typed loader for the config |
| `src/watchpet/canvas.py` | `Canvas` (design-space drawing replayed per resolution/layer), `State`, `Body` |
| `src/watchpet/parts.py` | Shared features, geometry helpers and celebration props |
| `src/watchpet/pets/` | One module per pet (`NAME`, `PALETTE`, `draw`), auto-discovered; `ROTATION` order |
| `src/watchpet/render.py` | Clip catalogue; renders clips into cropped body/detail `Strip`s and ambient |
| `src/watchpet/mood.py` | Config → WFF expressions (energy, branches); Python mirror `evaluate`/`select` |
| `src/watchpet/tones.py` | Colorways (`#hex` or `(skin, accent)`) → AMOLED OKLCH tones (`icon`, `reward`, etc.) |
| `src/watchpet/rim.py` | Around the pet: need lanes, utility slots, clock, pixel sprites; both styles |
| `src/watchpet/wff.py` | Small XML builders |
| `src/watchpet/face.py` | Assembles `watchface.xml`: data slots, energy/day nodes, daily & pinned pet trees, utilities |
| `src/watchpet/build.py` | Pipeline: render → resources → XML → validate → APK |
| `src/watchpet/android.py` | Toolchain (aapt2, zipalign, apksigner, validator) and adb helpers |
| `src/watchpet/preview.py` | Rim-composited contact sheet, colorway grid, clip GIFs and 4-up cheer loops |
| `src/watchpet/cli.py` | `watchpet` command |
| `face/` | Static Android bits: manifest, `watch_face_info.xml`, bundled fonts, their licences |
| `tools/fonts.py` | Prepares `face/res/font/` from upstream fonts (run by hand; output committed) |
| `tools/glance.py` | Measures the runtime's CPU over one glance at the watch |
| `tests/` | Mood logic via the mirror; pet contract |
| `.pi/skills/pet-craft/` | Project skill for designing/reworking pets, celebrations and colorways |
| `build/` | Generated: resources, APK, previews, screenshots (gitignored) |
| `scratch/` | Gitignored scratchpad: probes, mockups, non-durable notes |

## Build flow

```mermaid
flowchart LR
  cfg[config/watchpet.toml] --> mood[mood.py]
  pets[pets/*.py] --> render[render.py]
  render -->|body/detail WebPs, ambient PNG,<br/>pre-tinted react WebPs| res[build/res]
  rim[rim.py] -->|pixel sprites| res
  fonts[face/res/font] --> res
  mood -->|expressions| face[face.py]
  rim -->|need lanes, utility slots, clock| face
  render -->|boxes| face
  face -->|watchface.xml| res
  res --> android[android.py: validate, aapt2, sign]
  android --> apk[build/watchpet.apk] --> watch((watch))
```

## On the watch

```mermaid
flowchart TD
  fitbit[Fitbit provider] -->|GOAL_PROGRESS| slot[hidden data slot]
  slot -->|Reference| mv["[REFERENCE.metric_v/_g]"]
  mv --> energy["energy node → [REFERENCE.energy]"]
  native["[STEP_COUNT], [HEART_RATE], [HOUR_0_23], [MINUTE]"] --> energy
  energy --> cond{Condition, first match}
  native --> cond
  cond -->|asleep / cheerN / exercise / idleN| clip["body layer × daily tint + detail layer<br/>(a burst; cheers loop)"]
  mv --> lane["need lane: number, bar, pace tick, goal"]
  native --> lane
  tap((tap)) --> react["react_i (pre-tinted, today's colour)"]
  providers[user's providers] --> util["utility slots: icon + value"]
  cal["[YEAR], [DAY_OF_YEAR], [HOUR_0_23], [MINUTE]"] --> daynode["day node → [REFERENCE.day]"]
  daynode --> tones["tone nodes → [REFERENCE.pet_tone], [REFERENCE.daily_tone]"]
  daynode -->|pet = daily| petpick{Condition, today's pet}
  petpick --> cond & react
  tones --> clip & lane & util
```

Scene order (back to front): data slots, energy node, day node, tone nodes, pet (`ListConfiguration`
pet (`daily` or pinned) → style → pet clip `Condition`, tap reaction, need lanes, clock), utility
slots (each switches on pet and style inside its `Complication`).
