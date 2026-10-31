# Decisions

Curated record of durable, non-obvious project choices. Not a changelog.

```text
## YYYY-MM-DD — <short decision title>
Context: what forced the choice
Decision: what we chose
Tradeoff: what we gave up / what we rejected and why
Status: active | superseded by <date/title>
```

## 2026-10-26 — Watch Face Format only; extra metrics via hidden Fitbit slots

Context: Since January 2026, Wear OS only installs Watch Face Format (WFF) faces: declarative
XML, no code. WFF's own health data is just steps, step goal and heart rate.

Decision: Pure WFF 4, with no companion app. Each extra metric gets an invisible,
non-customizable `ComplicationSlot` bound by default to a Fitbit provider (`GOAL_PROGRESS`).
A `<Reference>` inside the slot republishes the value and goal as `[REFERENCE.<metric>_v/_g]`,
so they can be used anywhere in the scene. This was verified on a Pixel Watch 3: it binds
without a prompt, updates live, works in conditions, and works at alpha 0.

Tradeoff:

- The face can't remember anything: no sleep data, no real wake time, no "this just
  happened" events.
- It depends on Fitbit's component class names (`mood.FITBIT`), which may change.
- A companion app (Health Connect or Health Services feeding a complication) was deferred.
  It is the path if these limits start to matter.

Status: active

## 2026-10-26 — Mood is a stateless function of today's numbers and the clock

Context: WFF can't store state. A celebration needs a "just crossed the goal" signal.

Decision:

- Mood is the pace ratio against a time-based expected fraction of the goal, mapped through
  per-metric bands to levels 0–4.
- Energy is the weighted mean level of the metrics that have data; with no data it is 2,
  neutral.
- A celebration plays and loops while progress is within `celebrate_window` past a milestone.

Tradeoff: If you stop right after a milestone, the celebration keeps playing until you move
again. The user preferred that to play-once-per-wrist-raise. True one-off events need a
companion app.

Status: active

## 2026-10-26 — Pets are code-drawn; one drawing gives both styles and a tintable layer

Context: Two pets, each needing pixel and vector styles, a daily colour, and many clips.
Hand-drawn assets would multiply.

Decision:

- **One drawing:** pets draw once in design space through `Canvas`. Replayed on a 114-px grid
  it becomes pixel art; on a 4× supersampled canvas it becomes vector.
- **Two layers:** colours are split into a grey `Body` layer, which the watch multiplies by
  today's tint via `Transform target="tintColor"`, and a fixed-colour detail layer. The two
  WebP layers play in sync.
- **Tap reaction:** WFF starts only the topmost element under a tap. So the reaction is
  flattened and pre-tinted once per palette colour, and today's copy is picked by a
  day-of-year `Condition`.

Tradeoff:

- Tinting is a multiply, so palettes must suit a grey ramp.
- Detail colours (eyes, blush) never tint.
- The reaction costs one asset per palette colour.

Status: active

## 2026-10-26 — Mood logic is generated WFF expressions mirrored in Python

Context: The on-watch logic is a large expression that is hard to test on a device.

Decision: `mood.py` emits every expression from config, using a deliberately small subset:
arithmetic, comparisons, `&&`, `||`, `clamp`, `[SOURCES]`. `mood.evaluate` runs the same
strings in Python, and tests and `watchpet simulate` use it.

Tradeoff: New expression features must be added to the mirror, or tests silently stop
reflecting the watch.

Status: active

## 2026-10-26 — Build with the raw Android toolchain, not Gradle

Context: A WFF face is a resource-only APK with no code.

Decision: Python calls `aapt2 compile/link`, `zipalign` and `apksigner` directly. Google's
`wff-validator.jar` is downloaded from the google/watchface release into `.cache/`, and every
build is validated.

Tradeoff: No Android Studio integration or Gradle plugins. Play Store bundles (AAB) aren't
produced, which is fine because the face is sideloaded.

Status: active

## 2026-10-26 — Accept Google's memory-footprint estimate over the Play limit

Context: Google's `memory-footprint.jar` estimates about 180 MB in active mode against a
100 MB Play limit. It counts every frame of every branch as decoded at once.

Decision: Accept it. The face is sideloaded, not published. The measured renderer PSS on the
watch was about 41 MB with the face active.

Tradeoff: Publishing to Play would require fewer frames, smaller clips, or fewer branches.

Status: active
