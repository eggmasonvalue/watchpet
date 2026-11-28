# Watch Pet

A Wear OS watch face with a small pet that reflects **today's** activity. It isn't a habit
tracker: there are no streaks and nothing carries over. The pet only knows how today is going,
judged against your own goal and the time of day.

| Pet | Behind pace | On pace | Way ahead | Goal milestones |
|---|---|---|---|---|
| **Mochi** (blob) | slumped, droopy, dim | round, calm | bouncy, sparkly | jumps with confetti & crown |
| **Ember** (campfire) | small, dim flame | steady flame | big, bright, sparks | escalating fireworks & crown |
| **Apex** (F1 car) | cold Hards, high | Mediums, rake | low Softs, sparks | flag → burnout → spray → night GP |
| **Beacon** (lighthouse) | short beam, calm | steady sweep | wide prism, chop | sweep → regatta → aurora → compass |
| **Bonsai** (tree) | drooping boughs | full canopy | lush pads, bloom | sakura → butterflies → moon → vortex |
| **Drip** (lava lamp) | cooled wax base | rising blob | convection orbs | figure-8 → uncorked → orbit → wheel |
| **Lean** (MotoGP bike) | nearly upright | cornering lean | 54°+ elbow sparks | wheelie → burnout → flares → laurels |
| **Moka** (espresso pot) | tiny pilot flame | steady burner | chugging, steam | rings → cup pour → hearts → geysers |
| **Orbit** (planet) | sleepy tilt | steady moon | bright rings | comet → cross-orbit → nebula → eclipse |
| **Origami** (crane) | low hover, droop | poised glide | high hover, flaps | wind → wingmates → flock → mandala |
| **Redline** (tach) | low idle RPM | mid sweep | redline, LEDs | pops → twin turbos → warp → V10 flame |
| **Spin** (turntable) | outer groove | steady 33 RPM | inner groove, beat | waves → 7-band EQ → lasers → disco |
| **Swish** (basketball) | flat slow bounce | court dribble | crossover handle | swish → buzzer → on fire → shatter |
| **Tempo** (metronome) | high weight, slow | mid swing | low weight, fast | bell → staff → wave rings → organ |

- **Your goals are the pet's needs.** Each goal runs across the top of the face as one lane:
  icon, today's number, a bar and the goal. When you're behind, the stretch you owe is lit; when
  you're ahead, a notch marks where you should be by now. A reached goal turns a second colour and
  sparkles; going past it starts a second lap.
- **Mood follows pace, not totals.** At 09:00 you are compared with what 09:00 should look like.
- **Celebrations escalate** at 100%, 125%, 150% and 200% of your goal.
- **Exercising** (heart rate ≥ 110) and **asleep** (22:00–05:00) have their own animations.
- **Tap the pet** for a reaction.
- **Easy on the battery.** When the screen wakes, the pet animates for a few seconds, then holds
  still. Celebrations keep going while they last.
- **A new pet and colour every waking day** (`05:00`), or pin any pet in Customize. Everything
  around the pet is drawn in tones of today's colour.
- **The pet gets the room.** The clock is small, at the bottom; six complications hug the rim as
  an icon and a value each. Defaults: sunrise/sunset, heart rate, date, battery, steps and
  notifications.
- **Settings on the watch:** pet (`Daily` rotation by default, or any of the 14 pets), style
  (vector or pixel; pixel turns the bars into cells and the type into a pixel font), and the six
  complications.

The default metric is Fitbit calories. Built with the declarative
[Watch Face Format](https://developer.android.com/training/wearables/wff) (WFF 4, Wear OS 6+);
there is no app code on the watch.

## Requirements

- A Wear OS 6+ watch with the Fitbit app (developed on a Pixel Watch 3, Wear OS 7), with
  wireless debugging paired
- Python 3.12 and [uv](https://docs.astral.sh/uv/)
- Android SDK with `build-tools`, a `platforms/android-3x` and `platform-tools`
- JDK 17+

Gradle is not needed.

## Setup

Create `.env` in the repo root (it is gitignored):

```ini
ANDROID_HOME=C:/path/to/android-sdk
JAVA_HOME=C:/path/to/jdk
ANDROID_SERIAL=192.168.0.101:33967   # the watch, as shown by `adb devices`
```

```sh
uv sync
uv run watchpet install     # render, validate, package, install and activate
```

To change settings on the watch, long-press the face and choose **Customize**.

## Commands

| Command | What it does |
|---|---|
| `uv run watchpet build` | Builds `build/watchpet.apk` |
| `uv run watchpet install` | Builds, installs and activates the face |
| `uv run watchpet preview [--pet NAME]` | Writes rim-composited sheet, palette grid and clip/cheer GIFs |
| `uv run watchpet shot [name] [--tap X,Y]` | Saves a screenshot of the watch to `build/shots/` |
| `uv run watchpet simulate 18.5 -m calories=1500/2746 --hr 80` | Prints which clip plays at that moment |

`build` and `install` also accept these options:

- `--set pet=ember --set style=pixel` changes the initial settings. It reinstalls from scratch
  so they take effect.
- `--config FILE` (before the subcommand) uses a different tuning file.

## Tuning

Edit [`config/watchpet.toml`](config/watchpet.toml), then reinstall:

- the waking window
- pet size and position
- the exercise heart-rate threshold
- the celebration milestones
- each metric's source, pace curve, bands and weight

Add a metric by adding a `[metrics.<name>]` table; each metric is also a need lane on the face.
Sources: `native:steps` and `fitbit:{calories,azm,floors,distance,steps}`. A metric may set
`icon` to a name in `rim.ICONS`.

## Adding a pet

Create one module in [`src/watchpet/pets/`](src/watchpet/pets) that defines:

- `NAME`
- `PALETTE`, a list of `"#rrggbb"` hexes or `("#skin", "#accent")` livery pairs
- `draw(canvas, state)`

The build picks it up automatically. Then:

1. Run `uv run pytest` to check the pet contract.
2. Run `uv run watchpet preview` to see every clip.

## Licence

[MIT](LICENSE). Bundled fonts keep their own licences, in [`face/licenses/`](face/licenses):
Fredoka and Press Start 2P (SIL OFL 1.1), Material Symbols (Apache 2.0).
