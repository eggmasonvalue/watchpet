"""Toolchain: package resources into a signed WFF APK and talk to the watch. No Gradle.

Needs ANDROID_HOME (build-tools, platforms, platform-tools) and JAVA_HOME; values in a repo-root
``.env`` are loaded first. ANDROID_SERIAL picks the watch when several devices are attached.
"""

import os
import shutil
import subprocess
import time
import urllib.request
from functools import cache
from pathlib import Path

from .config import ROOT

CACHE = ROOT / ".cache"
VALIDATOR_URL = "https://github.com/google/watchface/releases/latest/download/wff-validator.jar"
WFF_VERSION = 4


def load_env(path: Path = ROOT / ".env") -> None:
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def _need(var: str) -> Path:
    if not (val := os.environ.get(var)):
        raise SystemExit(f"{var} is not set (put it in .env or the environment)")
    return Path(val)


def _exe(path: Path) -> str:
    for ext in ("", ".exe", ".bat"):
        if (p := path.with_name(path.name + ext)).exists():
            return str(p)
    raise SystemExit(f"missing tool: {path}")


@cache
def tools() -> dict[str, str]:
    sdk, jdk = _need("ANDROID_HOME"), _need("JAVA_HOME")
    bt = max((sdk / "build-tools").iterdir(), key=lambda p: [int(x) if x.isdigit() else -1 for x in p.name.split(".")])
    jar = max((sdk / "platforms").glob("android-*/android.jar"), key=lambda p: p.parent.name)
    return {
        "aapt2": _exe(bt / "aapt2"),
        "zipalign": _exe(bt / "zipalign"),
        "apksigner": _exe(bt / "apksigner"),
        "android_jar": str(jar),
        "java": _exe(jdk / "bin" / "java"),
        "keytool": _exe(jdk / "bin" / "keytool"),
        "adb": _exe(sdk / "platform-tools" / "adb"),
    }


def run(*cmd: str, capture: bool = False) -> str:
    env = {**os.environ, "PATH": f"{Path(tools()['java']).parent}{os.pathsep}{os.environ.get('PATH', '')}"}
    res = subprocess.run(cmd, check=False, capture_output=True, text=True, env=env)
    if res.returncode:
        raise SystemExit(f"$ {' '.join(cmd)}\n{res.stdout}{res.stderr}")
    return res.stdout + res.stderr if capture else ""


def validate(xml: Path) -> None:
    jar = CACHE / "wff-validator.jar"
    if not jar.exists():
        CACHE.mkdir(exist_ok=True)
        urllib.request.urlretrieve(VALIDATOR_URL, jar)
    out = run(tools()["java"], "-jar", str(jar), str(WFF_VERSION), str(xml), capture=True)
    if "FAILED" in out or "SEVERE" in out:
        raise SystemExit(out)


def keystore() -> tuple[Path, str]:
    """The Android debug keystore if present, else a project-local one."""
    if (home := Path.home() / ".android" / "debug.keystore").exists():
        return home, "android"
    ks = CACHE / "debug.keystore"
    if not ks.exists():
        CACHE.mkdir(exist_ok=True)
        run(
            tools()["keytool"],
            "-genkeypair",
            "-keystore",
            str(ks),
            "-storepass",
            "android",
            "-alias",
            "androiddebugkey",
            "-keypass",
            "android",
            "-keyalg",
            "RSA",
            "-validity",
            "10000",
            "-dname",
            "CN=Android Debug,O=Android,C=US",
        )
    return ks, "android"


def package(res: Path, manifest: Path, out: Path, version_code: int) -> Path:
    t = tools()
    work = out.parent / "apk"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    run(t["aapt2"], "compile", "--dir", str(res), "-o", str(work / "res.zip"))
    run(
        t["aapt2"],
        "link",
        "-o",
        str(work / "unsigned.apk"),
        "-I",
        t["android_jar"],
        "--manifest",
        str(manifest),
        "--min-sdk-version",
        "34",
        "--target-sdk-version",
        "36",
        "--version-code",
        str(version_code),
        "--version-name",
        "0.1",
        str(work / "res.zip"),
    )
    run(t["zipalign"], "-f", "4", str(work / "unsigned.apk"), str(work / "aligned.apk"))
    ks, pw = keystore()
    run(
        t["apksigner"], "sign", "--ks", str(ks), "--ks-pass", f"pass:{pw}", "--out", str(out), str(work / "aligned.apk")
    )
    return out


# --- device ---------------------------------------------------------------------------------------


def adb(*args: str, capture: bool = False) -> str:
    return run(tools()["adb"], *args, capture=capture)


def install(apk: Path, package_name: str, *, fresh: bool = False) -> None:
    """Install and activate. ``fresh`` uninstalls first so settings reset to the APK's defaults."""
    if fresh and package_name in adb("shell", "pm", "list", "packages", capture=True):
        adb("uninstall", package_name)
    adb("install", "-r", str(apk))
    adb("shell", "am", "force-stop", "com.google.wear.watchface.runtime")  # it caches the previous build
    adb(
        "shell",
        "am",
        "broadcast",
        "-a",
        "com.google.android.wearable.app.DEBUG_SURFACE",
        "--es",
        "operation",
        "set-watchface",
        "--es",
        "watchFaceId",
        package_name,
    )


def screenshot(path: Path, *, settle: float = 1.5, tap: tuple[int, int] | None = None) -> Path:
    """Wake the watch (screen timeout raised briefly, then restored) and capture the face.
    ``tap`` taps that point first and captures mid-reaction."""
    old = adb("shell", "settings", "get", "system", "screen_off_timeout", capture=True).strip() or "10000"
    adb("shell", "settings", "put", "system", "screen_off_timeout", "120000")
    try:
        adb("shell", "input", "keyevent", "KEYCODE_WAKEUP")
        time.sleep(settle)
        if tap:
            adb("shell", "input", "tap", str(tap[0]), str(tap[1]))
            time.sleep(0.3)
        png = subprocess.run([tools()["adb"], "exec-out", "screencap", "-p"], check=True, capture_output=True).stdout
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(png)
    finally:
        adb("shell", "settings", "put", "system", "screen_off_timeout", old)
    return path
