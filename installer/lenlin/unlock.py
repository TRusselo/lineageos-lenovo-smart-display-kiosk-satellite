"""Unlock verified boot, the only unlock Lenovo's bootloader allows.

`fastboot flashing unlock` is refused. The Android Things challenge and answer
(at_auth_unlock.py with this display's credentials) sets avb-locked to 0.
"""
from __future__ import annotations

import os

from lenlin.downloads import fetch
from lenlin.engine import Step, Trouble
from lenlin.identity import check_fastboot
from lenlin.modes import FASTBOOT_PROMPT
from lenlin.runner import CommandFailed
from lenlin.uvrun import uv_path, uv_python


def unlock(ctx, serial) -> None:
    from lenlin import flash
    tool = fetch("avb-unlock", ctx)
    # The script calls plain `fastboot`: the downloaded one comes first.
    env = {**os.environ, "PATH": os.pathsep.join([str(ctx.state["tools"].fastboot.parent), os.environ.get("PATH", "")])}
    older = False
    with ctx.ui.busy("Unlocking verified boot") as job:
        try:
            ctx.runner.run([*uv_python(uv_path(ctx), "--with", "pycryptodome"), tool / "at_auth_unlock.py", "-s", serial,
                            tool / "creds"], timeout=300, env=env)
        except CommandFailed as e:
            if "at-get-vboot-unlock-challenge" not in e.result.out or "unknown command" not in e.result.out:
                raise
            # Lenovo's first bootloader knows only its older command.
            older = True
            job.pause("This bootloader needs its older unlock command")
    if older:
        # Ask only now: the spinner is drawn over the place where the answer is typed.
        if not ctx.answer("forced"):
            flash.force_or_stop(ctx)
        with ctx.ui.busy("Unlocking verified boot the older way"):
            flash.fastboot(ctx, serial, "oem", "at-unlock-vboot", "default_credential", timeout=60)
    if check_fastboot(ctx, serial).locked:
        raise Trouble("The display is still locked. Nothing was changed on it.", FASTBOOT_PROMPT, device=True)


class UnlockStep(Step):
    name = "unlock"
    title = "Unlock the display"
    box = FASTBOOT_PROMPT

    def run(self, ctx) -> None:
        from lenlin import flash
        serial = flash.enter_fastboot(ctx)
        info = check_fastboot(ctx, serial)
        if info.old_bootloader and not ctx.answer("forced"):
            flash.force_or_stop(ctx)
        if info.locked is False:
            ctx.ui.say("It is already unlocked.")
            return
        unlock(ctx, serial)


