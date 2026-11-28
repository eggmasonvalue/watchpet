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
- **Tap reaction:** WFF starts only the topmost tappable element under a tap; plain parts
  drawn above it don't block the tap. So the reaction is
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

## 2026-10-31 — Goals are the pet's needs; the rim carries the data

Context: After a week on the wrist, v0 felt disconnected. The mood came from a hidden calorie
slot, so the pet drooped with no visible cause. Around it sat four generic gauges: thin white
arcs with text squeezed under them. On a pet face, how it feels decides whether it works.

Decision:

- **Needs:** every mood metric is drawn as a need lane across the top arc: icon, value, bar and
  goal. Pace is a tone boundary, not a mark: behind, the owed stretch is lit; ahead, a black notch
  (pixel: a dimmed cell) sits at pace. The goal sparkles when reached, and a second lap shows past
  100%. Numbers are always shown.
- **Space:** the pet is as large as fits (scale 1.6). The clock is small at the bottom; the
  system's status icons may overlap it.
- **Utilities:** six user complications hug the rim as an icon plus a value. They are not
  gauges, and they have sensible system defaults.
- **Colour:** each palette entry is either a `"#rrggbb"` hex or a `(skin, accent)` colorway pair.
  `Tones.of` keeps hues near their natural sRGB vibrancy peak on `#000000` AMOLED (`L >= 0.65` so
  reds and cobalts stay vivid instead of bleaching to pastel), promotes `accent` onto the rim when
  `skin` is metallic/neutral, draws utility icons in a calm companion `icon` tone, and reserves a
  dedicated `reward` tone (Championship Gold, or Diamond Ice on gold bars) exclusively for earned
  `100%+` moments (checkmark, sparkles, second lap). Wear OS themes the system from the face's
  colours, so the face is the source and can't read a system palette.
- **Layering:** need lanes are drawn above the tap reaction, so its glow never veils the rim.
- **Size:** the pet's peak states (Ember's big flame, Mochi's goal jump) reach the top arc at 1.6,
  so the pet doesn't grow further; spare room at the bottom moves it down instead.
- **Style toggle:** it restyles all of it.
  - Vector: Fredoka along the rim.
  - Pixel: Press Start 2P on a 2-px grid, bars made of cells on the pet's 4-px grid, and side
    labels turned exactly 90°. Text has a one-unit black outline, as game HUDs do, so it reads
    over the pet.
- **Fonts:** bundled, prepared by `tools/fonts.py`. Fredoka's digits are made equal-width.

Tradeoff:

- **Rejected after mockups and use:**
  - objects in the pet's world, such as orbs (they only suit mochi and leave uneven space);
  - a big top clock or side chips (both shrink the pet);
  - text stacked under arcs (thins them);
  - number-free gauges;
  - a white pace tick (it repeated the owed stretch's edge);
  - forcing `fill` to `L >= 0.80` (bleached crimsons and oranges to pastel salmon) and blind
    `hue + 60°` tertiary on utility icons (produced yellow-green mud on oranges, pink on silvers,
    and stole the `100%` reward colour);
  - Google's stock rim lanes as-is.
- **Icon placement:** a provider's icon can't be inlined in text, because `InlineImage` takes
  only bundled resources. Icon positions are computed from `textLength`: exact for digits,
  approximate for letters.
- **Pixel icons:** in pixel style, provider icons stay smooth.
- **XML size:** each tone is computed once, in a colour `Reference`. `watchface.xml` is still
  about 850 KB, mostly the utility slots: each one repeats its parts for every pet, style and
  complication type.

Status: active

## 2026-10-31 — Battery: calm clips play a burst, then hold still

Context: With the screen on, the face's runtime used about 315 ms of CPU per second (Ember, pixel,
Pixel Watch 3). Every animation frame redraws the whole face, so the cost is how long anything
animates, not what is drawn. With nothing animating it was about 50 ms/s.

Decision:

- Idle, exercise and asleep clips play 2 loops (about 4 s) each time they appear, then hold their
  first frame. Celebrations still loop while they last, and the tap reaction plays once per tap.
- Time of day comes from `[HOUR_0_23]` and `[MINUTE]` (`mood.MINUTES`), never a per-second source.
  `[SECONDS_IN_DAY]` re-evaluated the face every second and doubled the cost of a still face.

Measured with `tools/glance.py`: a still face uses about 23 ms/s. A 10 s glance costs about 1.8 s of
CPU instead of about 3.0 s.

Tradeoff:

- The pet is still for most of a long look. The user preferred that to a constant battery cost.
- Rejected after measuring:
  - a 4 s rest between loops (`delayRepeat`) only saved about 35%;
  - halving the clip frame rate saved about 14% and made motion choppy;
  - storing pixel clips at the 4-px grid and scaling them on the watch blurred them and saved
    nothing;
  - drawing a single clip without the mood `Condition` changed nothing;
  - dropping the pixel text outlines saved about 5%.

Status: active

## 2026-11-28 — Daily pet rotation rolls over at wake hour with a coprime palette stride

Context: With 14 pets, most of the roster would stay hidden behind Wear OS's face editor unless pets
rotate automatically, while users still want to pin a favourite on race weekends or by mood.

Decision:

- Add `daily` as the first and default option in `<ListConfiguration id="pet">`, alongside the 14
  pinned pet options.
- Publish one 1-based cyclic waking-day node (`[REFERENCE.day]`) from `[YEAR]`, `[DAY_OF_YEAR]` and
  `mood.MINUTES < cfg.wake * 60`, so both pet and colour stay with the sleeping pet past midnight
  and advance at `cfg.wake` (`05:00`).
- Step palette index by `(day + stride * floor(day / n_pets)) % n_colors` where
  `gcd(n_pets + stride, n_colors) == 1` and `(1 + stride) % n_colors != 0`, so rotated pets visit
  every palette entry (`14 × 8 = 112` `(pet, colorway)` pairs) and pinned pets still change colour
  every day.
- Share one `daily_<tone>` rim (`needs`, `clock`, `utility`) across a 14-way `<Condition>` on the
  existing WebP resources (`+30 KB` APK; measured `79.6 MB` active PSS on Pixel Watch 3).

Tradeoff:

- `watchface.xml` grows by about 1.0 MB for the `daily` condition branches and 112-slot tone table.
- Rotation order is a deterministic curated ring (`pets.ROTATION`), not random, because WFF has no
  persistent state.

Status: active
