# Map

Where things live and how data flows. Code is the source of truth for behaviour.

## Layout

| Path | Role |
|---|---|
| `config/watchpet.toml` | Build-time tuning: waking window, layout, mood thresholds, metrics |
| `src/watchpet/config.py` | Typed loader for the config |
| `src/watchpet/canvas.py` | `Canvas` (design-space drawing replayed per resolution/layer), `State`, `Body` |
| `src/watchpet/parts.py` | Shared features: eyes, mouth, blush, zzz, confetti, aura, crown, hearts |
| `src/watchpet/pets/` | One module per pet (`NAME`, `PALETTE`, `draw`); auto-discovered |
| `src/watchpet/render.py` | Clip catalogue; renders clips into cropped body/detail `Strip`s and ambient |
| `src/watchpet/mood.py` | Config → WFF expressions (energy, branches); Python mirror `evaluate`/`select` |
| `src/watchpet/face.py` | Assembles `watchface.xml`: data slots, energy node, pet tree, clock, rim slots |
| `src/watchpet/build.py` | Pipeline: render → resources → XML → validate → APK |
| `src/watchpet/android.py` | Toolchain (aapt2, zipalign, apksigner, validator) and adb helpers |
| `src/watchpet/preview.py` | Contact sheet + GIFs for visual review |
| `src/watchpet/cli.py` | `watchpet` command |
| `face/` | Static Android bits: manifest, `watch_face_info.xml` |
| `tests/` | Mood logic via the mirror; pet contract |
| `build/` | Generated: resources, APK, previews, screenshots (gitignored) |
| `scratch/` | Gitignored scratchpad: probes, mockups, non-durable notes |

## Build flow

```mermaid
flowchart LR
  cfg[config/watchpet.toml] --> mood[mood.py]
  pets[pets/*.py] --> render[render.py]
  render -->|body/detail WebPs, ambient PNG,<br/>pre-tinted react WebPs| res[build/res]
  mood -->|expressions| face[face.py]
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
  native["[STEP_COUNT], [HEART_RATE], [SECONDS_IN_DAY]"] --> energy
  energy --> cond{Condition, first match}
  native --> cond
  cond -->|asleep / cheerN / exercise / idleN| clip[body layer × daily tint + detail layer]
  tap((tap)) --> react["react_i (pre-tinted, today's colour)"]
```

Scene order (back to front): data slots, energy node, pet (`ListConfiguration` pet → style →
`Condition`), clock (`ListConfiguration` ground / arc / off), rim slots.
