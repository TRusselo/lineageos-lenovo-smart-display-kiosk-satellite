"""Only a Lenovo Smart Display 8 (SD-8501F, "amber") gets past here.

The 10" display has the same product name in fastboot. The two are told apart
by a hardware ID there, and by the screen's size once a system runs.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

from lenlin.engine import Stop
from lenlin.ui import choose

PRODUCT = "msm8x53"
# at-perm-attr-hash in fastboot -> the display's size in inches.
HARDWARE_IDS = {"802e273eca8ccaaa69b1623f96cd7e11": 8, "d297f657599cca07f365a13dfa8d3ec6": 10}
SCREENS = ("800x1280", "1280x800")
FIRST_FIRMWARE = "OIMK.211005.001/7795499:userdebug"
OLD_PROJECT = "https://github.com/TRusselo/lenovo-display-ha-kiosk"


@dataclass
class Fastboot:
    """What the bootloader says about the display."""
    current: str
    successful: dict        # slot -> whether it has started before
    locked: bool | None     # None: this bootloader does not say
    old_bootloader: bool


def getvar(ctx, serial, name) -> str:
    try:
        out = ctx.runner.run([ctx.state["tools"].fastboot, "-s", serial, "getvar", name], check=False, timeout=20).out
    except subprocess.TimeoutExpired:       # the 2018 bootloader can hang on at-vboot-state
        return ""
    return out


def value(out: str, key: str) -> str:
    m = re.search(rf"^(?:\(bootloader\)\s*)?{re.escape(key)}[:=][ \t]*(\S*)", out, re.M)
    return m.group(1) if m else ""


def check_fastboot(ctx, serial) -> Fastboot:
    """Stop for anything that is not the 8" display, or the 10" one that already runs our system."""
    product = value(getvar(ctx, serial, "product"), "product")
    vboot = getvar(ctx, serial, "at-vboot-state")
    if product != PRODUCT:
        if not product:
            raise subprocess.TimeoutExpired("getvar product", 20)
        raise Stop(f"This is not a Lenovo Smart Display (it says {product}). Nothing was changed.")
    found = value(vboot, "at-perm-attr-hash")
    if found and found not in HARDWARE_IDS:
        raise Stop(f"This is not the 8-inch display (SD-8501F) or the 10-inch one (SD-X701F). For other displays, "
                   f"see {OLD_PROJECT}. Nothing was changed.")
    if not found and not ctx.answer("is_8_inch") and ctx.state.get("start") not in ("first", "lineage"):
        ctx.ui.say("This display does not say which model it is. Look at the label under it: the 8-inch one is SD-8501F. "
                   "The 10-inch one (SD-X701F) can only be updated from LineageOS.")
        if not choose(ctx.ui, "Type 8501 if the label says SD-8501F, or press Enter to stop: ", "8501"):
            raise Stop("Stopped. Nothing was changed.")
        ctx.state.setdefault("answers", {})["is_8_inch"] = True
    locked = value(vboot, "avb-locked")
    old = locked == ""
    if old:
        locked = {"yes": "0"}.get(value(getvar(ctx, serial, "unlocked"), "unlocked"), "")
    # An unlocked 10" with no known system yet is started once to see which it has: only ours goes on.
    if HARDWARE_IDS.get(found) == 10 and ctx.state.get("start") != "lineage" and (
            ctx.state.get("start") or locked != "0"):
        raise Stop("This is the 10-inch display (SD-X701F). The installer can only repartition and update it while it "
                   "already runs LineageOS from this project: start it, connect it and run this again. To install "
                   f"from Lenovo's system, see {OLD_PROJECT}. Nothing was changed.")
    return Fastboot(
        current=value(getvar(ctx, serial, "current-slot"), "current-slot").lstrip("_") or "a",
        successful={s: value(getvar(ctx, serial, f"slot-successful:{s}"), f"slot-successful:{s}") == "yes" for s in "ab"},
        locked=None if locked == "" else locked == "1", old_bootloader=old)


def partition_size(ctx, serial, name) -> int | None:
    """In bytes, or None when the bootloader does not say."""
    try:
        return int(value(getvar(ctx, serial, f"partition-size:{name}"), f"partition-size:{name}"), 16)
    except ValueError:
        return None


def prop(ctx, serial, name) -> str:
    return ctx.runner.run([ctx.state["tools"].adb, "-s", serial, "shell", "getprop", name], check=False,
                          timeout=20).out.strip()


def running(ctx, serial) -> str:
    """The system a started device runs: "lineage", "first" (our first firmware), or "" for none of ours."""
    if prop(ctx, serial, "ro.product.device") == "amber" and prop(ctx, serial, "ro.echo.release"):
        return "lineage"
    if FIRST_FIRMWARE not in prop(ctx, serial, "ro.build.fingerprint"):
        return ""
    size = ctx.runner.run([ctx.state["tools"].adb, "-s", serial, "shell", "wm", "size"], check=False, timeout=20).out
    m = re.search(r"Physical size:\s*(\d+x\d+)", size)
    if m and m.group(1) not in SCREENS:
        raise Stop(f"This is the 10-inch display, on the earlier project's system. The installer cannot take it from "
                   f"there yet: see {OLD_PROJECT}. Nothing was changed.")
    return "first" if m else ""
