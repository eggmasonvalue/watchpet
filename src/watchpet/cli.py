"""watchpet: build, install, preview and simulate the pet watch face."""

import argparse
import os
import time

from . import android, mood
from .config import load


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="watchpet", description=__doc__)
    ap.add_argument("--config", help="tuning file (default config/watchpet.toml)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, desc in (("build", "build the APK"), ("install", "build, install and activate on the watch")):
        p = sub.add_parser(name, help=desc)
        p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="initial pet|style")
    p = sub.add_parser("preview", help="contact sheet + GIFs of every clip in build/preview")
    p.add_argument("--pet", action="append", default=[], help="render only this pet (repeatable)")
    p = sub.add_parser("shot", help="screenshot the watch into build/shots")
    p.add_argument("name", nargs="?", default=None)
    p.add_argument("--tap", metavar="X,Y", help="tap here first and capture the reaction")
    p = sub.add_parser("simulate", help="which clip plays at a given moment")
    p.add_argument("hour", type=float, help="e.g. 18.5 for 18:30")
    p.add_argument("--hr", type=float, default=70)
    p.add_argument("-m", "--metric", action="append", default=[], metavar="NAME=VALUE/GOAL")
    args = ap.parse_args(argv)
    android.load_env()
    if args.config:
        os.environ["WATCHPET_CONFIG"] = args.config

    if args.cmd in ("build", "install"):
        from .build import PACKAGE, build

        apk = build(defaults=dict(s.split("=", 1) for s in args.set))
        print(f"built {apk}")
        if args.cmd == "install":
            android.install(apk, PACKAGE, fresh=bool(args.set))
            print("installed and activated")
    elif args.cmd == "preview":
        from .build import BUILD, render_all
        from .preview import write

        for path in write(render_all(load(), only=set(args.pet) or None), BUILD / "preview"):
            print(path)
    elif args.cmd == "shot":
        from .build import BUILD

        tap = tuple(int(n) for n in args.tap.split(",")) if args.tap else None
        print(android.screenshot(BUILD / "shots" / f"{args.name or time.strftime('%H%M%S')}.png", tap=tap))
    elif args.cmd == "simulate":
        metrics = {}
        for m in args.metric:
            name, vg = m.split("=")
            v, g = vg.split("/")
            metrics[name] = (float(v), float(g))
        clip, energy = mood.select(load(), mood.Day(args.hour, args.hr, metrics))
        print(f"{clip}  (energy {energy:.2f} / 4)")


if __name__ == "__main__":
    main()
