# Watch Pet

A Wear OS watch face with a small pet that reflects **today's** activity. It isn't a habit
tracker: there are no streaks and nothing carries over. The pet only knows how today is going,
judged against your own goal and the time of day.

<p align="center">
  <a href="src/watchpet/pets/mochi.py"><img src="docs/media/mochi.gif" width="120" alt="Mochi — blob" /></a>
  <a href="src/watchpet/pets/apex.py"><img src="docs/media/apex.gif" width="120" alt="Apex — F1 car" /></a>
  <a href="src/watchpet/pets/moka.py"><img src="docs/media/moka.gif" width="120" alt="Moka — espresso pot" /></a>
  <a href="src/watchpet/pets/orbit.py"><img src="docs/media/orbit.gif" width="120" alt="Orbit — planet" /></a>
  <a href="src/watchpet/pets/swish.py"><img src="docs/media/swish.gif" width="120" alt="Swish — basketball" /></a>
  <a href="src/watchpet/pets/bonsai.py"><img src="docs/media/bonsai.gif" width="120" alt="Bonsai — tree" /></a>
  <a href="src/watchpet/pets/spin.py"><img src="docs/media/spin.gif" width="120" alt="Spin — turntable" /></a>
  <a href="src/watchpet/pets/lean.py"><img src="docs/media/lean.gif" width="120" alt="Lean — MotoGP bike" /></a>
  <a href="src/watchpet/pets/drip.py"><img src="docs/media/drip.gif" width="120" alt="Drip — lava lamp" /></a>
  <a href="src/watchpet/pets/origami.py"><img src="docs/media/origami.gif" width="120" alt="Origami — crane" /></a>
  <a href="src/watchpet/pets/redline.py"><img src="docs/media/redline.gif" width="120" alt="Redline — tach" /></a>
  <a href="src/watchpet/pets/beacon.py"><img src="docs/media/beacon.gif" width="120" alt="Beacon — lighthouse" /></a>
  <a href="src/watchpet/pets/ember.py"><img src="docs/media/ember.gif" width="120" alt="Ember — campfire" /></a>
  <a href="src/watchpet/pets/tempo.py"><img src="docs/media/tempo.gif" width="120" alt="Tempo — metronome" /></a>
</p>

<p align="center">
  <em>14 pets on daily rotation — each loops through asleep, behind pace, ahead, exercising, and its 200% celebration.</em>
</p>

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

<p align="center">
  <img src="docs/media/mochi.gif" width="148" alt="Mochi in vector style" />
  <img src="docs/media/mochi_pixel.gif" width="148" alt="Mochi in pixel style" />
</p>

<p align="center"><em>Vector and pixel styles — switchable right on the watch.</em></p>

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
