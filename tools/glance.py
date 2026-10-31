"""CPU the watch-face runtime spends on one glance: wake the screen, let it time out, sleep.

    uv run python tools/glance.py [seconds=14]

Prints CPU milliseconds per ~0.7 s sample, then the total. Compare builds on the same pet, style and
battery level, off the charger; a low battery or charging changes CPU clocks. Changes no settings.
"""

import sys
import time
from itertools import pairwise

from watchpet import android

RUNTIME = "com.google.wear.watchface.runtime"


def shell(cmd: str) -> str:
    return android.adb("shell", cmd, capture=True).strip()


def main(seconds: float = 14) -> None:
    pid = shell(f"pidof {RUNTIME}")

    def cpu() -> int:  # utime + stime, in 10 ms jiffies
        return sum(int(v) for v in shell(f"cut -d' ' -f14,15 /proc/{pid}/stat").split()) * 10

    start, samples = time.time(), [cpu()]
    shell("input keyevent KEYCODE_WAKEUP")
    while time.time() - start < seconds:
        time.sleep(0.7)
        samples.append(cpu())
    steps = " ".join(str(b - a) for a, b in pairwise(samples))
    print(f"{steps} | total {samples[-1] - samples[0]} ms")


if __name__ == "__main__":
    android.load_env()
    main(*map(float, sys.argv[1:2]))
