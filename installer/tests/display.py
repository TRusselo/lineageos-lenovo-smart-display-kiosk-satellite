"""A pretend display on a pretend cable, with a pretend person who does what the screen says.

Time is pretend too: ctx.sleep moves it, so a wait of three hours takes no time.
"""
from __future__ import annotations

import base64
import contextlib
import errno
import hashlib
import io
import re
import subprocess
import tarfile
from pathlib import Path

from lenlin import backup, table
from lenlin.engine import Context, Paths
from lenlin.modes import Mode
from lenlin.runner import CommandFailed, Result, Tools, hidden
from tests.gpt import DISK, filled, make

SERIAL = "HUA00TEST"
PARTS = ("system", "vendor", "oem", "boot", "vbmeta")
SECTORS_MAIN, SECTORS_SPARE = 34, 33


STORE = """<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<WifiConfigStoreData>
<NetworkList>
<Network>
<WifiConfiguration>
<string name="SSID">&quot;HomeNet&quot;</string>
</WifiConfiguration>
<IpConfiguration>
<string name="IpAssignment">DHCP</string>
<string name="ProxySettings">NONE</string>
</IpConfiguration>
</Network>
</NetworkList>
</WifiConfigStoreData>
"""


class Stuck(BaseException):
    """The run waits for something that never comes. Not an Exception, so nothing can swallow it."""


MINE = ["./app", "./app/theirs.apk", "./data", "./data/settings.xml"]       # what a copy of user storage has
LINES = b"a\nb\r\nc\x1ad"        # what the adb of Windows changes


class Display:
    def __init__(self, system="stock", *, slot="a", layout="userdata in the middle", chip=None, release="2026.12.1", swapped=False, whole=False):
        self.now = 1000.0
        self.system = system
        self.active = slot
        self.release = release
        old = {"stock": "stock", "first": "stock", "lineage": "2026.11.1"}[system]
        self.parts = {f"{p}_{s}": "stock" for p in PARTS for s in "ab"}
        for p in PARTS:
            self.parts[f"{p}_{slot}"] = {"stock": "stock", "first": "first"}.get(system, old)
        self.good = {s: s == slot or system == "stock" for s in "ab"}
        self.locked = system == "stock"
        self.bootloader = "2021"
        self.hash = "802e273eca8ccaaa69b1623f96cd7e11"
        self.screen = "800x1280"
        self.disk = chip if whole else DISK     # what the table was made for
        self.old = filled(table.LAYOUTS[layout].old, chip) if whole else table.LAYOUTS[layout].old
        self.table = list(make(self.old, disk=self.disk, spare_flags=not chip or whole, swapped=swapped))
        self.chip = chip or DISK            # some storage chips are bigger than the table says
        # Their end has a table for the whole chip, which the bootloader keeps its slot flags in.
        self.tail = make(table.LAYOUTS["userdata in the middle"].old, self.chip)[1]
        self.files: dict = {}
        self.props: dict = {}
        self.data = "the owner's"           # what is in user storage: theirs, or "fresh", or "half" of it
        self.stopped = False                # Android, with only its shell left
        self.crypto = "unsupported"
        self.bad_data = False               # LineageOS does not start with the old data
        self.wifi = None if system == "stock" else "HomeNet"
        self.networks = {"HomeNet": "hunter22"}
        self.kiosk = system != "stock"
        self.owner = self.kiosk
        self.accounts = False
        self.installing = False             # the system's own installer of Kiosk Satellite runs
        self.updater = True
        self.no_store = False               # and cannot get it
        self.store = STORE
        self.wifi_on = True
        self.address = "192.0.2.7"
        self.erased = False
        self.mode, self.next = Mode.NONE, []
        self.plugged = True
        self.phone = False
        self.calls: list = []
        self.forbidden: list = []
        self.never_starts: set = set()      # slots where LineageOS does not start
        self.root = False
        if system != "stock":
            self.mode = Mode.ADB

    # time

    def sleep(self, seconds):
        self.now += seconds
        self.naps = getattr(self, "naps", 0) + 1
        if self.naps > 6000:
            raise Stuck(f"mode {self.mode}, next {self.next}, system {self.running()} in slot {self.active}")
        while self.next and self.next[0][0] <= self.now:
            self._enter(self.next.pop(0)[1])
        if self.mode == Mode.ADB and self.running() not in ("stock", "first"):
            if self.wifi and self.installing:
                self.online = getattr(self, "online", self.now)
                if self.now - self.online > 60:
                    self.kiosk, self.owner, self.installing = not self.no_store, not (self.accounts or self.no_store), False

    def clock(self):
        return self.now

    def _enter(self, mode):
        self.mode = mode
        self.root = False
        if mode == Mode.ADB:
            self.good[self.active] = True
            self._service()
            found = re.search(r'"LinkAddress">(.*?)<', self.store)
            self.address = found[1] if found else "192.0.2.7"

    def _service(self):
        """init's echo_ks_install: one run for each start, and one more when asked for."""
        self.__dict__.pop("online", None)
        self.installing = (self.running() not in ("stock", "first") and not self.kiosk
                           and self.props.get("persist.echo.ks_install") != "0")

    # what it does

    def slots(self):
        try:
            return table.read_table(*self.table)
        except table.Refused:
            return None

    def size(self, name):
        return next(((p.last - p.first + 1) * 512 for p in self.slots() if p.name == name), None)

    def old_layout(self):
        now = [(p.name, p.first, p.last) for p in self.slots() or []]
        return now == self.old

    def running(self):
        return self.parts[f"system_{self.active}"]

    def start(self, gap=3.0):
        """Power comes on without buttons."""
        self.mode, self.next, self.stopped = Mode.NONE, [], False
        contents = {self.parts[f"{p}_{self.active}"] for p in PARTS}
        if self.slots() is None:
            return
        if len(contents) != 1:
            self.next = [(self.now + gap + 5, Mode.FASTBOOT)]
        elif contents == {"stock"} or self.active in self.never_starts or (
                self.erased and (self.data == "half" or self.data != "fresh" and self.bad_data)):
            return
        else:
            self.next = [(self.now + gap + 40, Mode.ADB)]

    def buttons(self, mode, gap=5.0):
        self.mode = Mode.NONE
        self.next = [] if mode == Mode.FASTBOOT and self.slots() is None else [(self.now + gap, mode)]

    def power_cut(self):
        self.start()

    def seen(self):
        found = []
        if self.plugged and self.mode != Mode.NONE:
            found.append((self.mode, SERIAL))
        if self.phone:
            found.append((Mode.ADB, "PHONE1"))
        return found

    @property
    def fastboot_reachable(self):
        """By the buttons, or by EDL mode when the table was lost."""
        return self.slots() is not None

    # commands

    def adb(self, args):
        if args[0] == "devices":
            words = {Mode.ADB: "device", Mode.RECOVERY: "recovery"}
            return "List of devices attached\n" + "".join(f"{s}\t{words[m]}\n" for m, s in self.seen() if m in words)
        if args[0] == "kill-server":
            return ""
        assert args[0] == "-s", args
        serial, args = args[1], args[2:]
        if serial == "PHONE1" and self.phone:
            return "Pixel" if args[-1].endswith("model") else ""
        if not self.plugged or self.mode not in (Mode.ADB, Mode.RECOVERY) or serial != SERIAL:
            raise CommandFailed(["adb"], Result(1, "device not found"))
        if args[0] == "reboot":
            if args[1:] == ["bootloader"]:
                self.buttons(Mode.FASTBOOT)
            else:
                self.start()
            return ""
        if args[0] == "root":
            self.root = True
            return "restarting adbd as root"
        if args[0] == "install":
            return "Success"
        if args[0] == "pull":
            if args[1].endswith("WifiConfigStore.xml"):
                Path(args[2]).write_bytes(self.store.encode())
                return "1 file pulled"
            Path(args[2]).write_bytes(self.files[str(args[1])])
            return "1 file pulled"
        if args[0] == "push":
            source, target = Path(args[1]), args[2]
            if source.is_dir():
                for f in source.rglob("*"):
                    if f.is_file():
                        self.files[f"{target}{source.name}/{f.relative_to(source).as_posix()}"] = f.read_bytes()
            else:
                self.files[target + source.name if target.endswith("/") else target] = source.read_bytes()
            return "1 file pushed"
        assert args[0] == "shell", args
        return self.shell(" ".join(args[1:]))

    def stream(self, args, save, feed, garbled):
        """Always through the adb of Windows, which takes the file for text: a line end becomes two bytes on the
        way out and one on the way in, and Ctrl-Z ends the file."""
        self.adb([*args[:2], "shell", "id -u"])       # it has to be there
        assert args[2:4] == ["shell", "-T"] and len(args) == 5 and self.root, args
        command = args[4]
        assert self.stopped or "sha256sum" in command, args
        assert "|" not in command or "set -o pipefail" in command, "a tar that failed goes unseen"
        if save:
            assert self.data == "the owner's", f"copies {self.data} data"
            tar = io.BytesIO()
            with tarfile.open(fileobj=tar, mode="w") as t:
                for name in MINE[:2] if garbled else MINE:
                    entry = tarfile.TarInfo(name)
                    entry.size = len(LINES)
                    t.addfile(entry, io.BytesIO(LINES))
            out = tar.getvalue()
            if "| base64 -w 0" in command:
                out = base64.b64encode(out)
            Path(save).write_bytes(out.replace(b"\n", b"\r\n"))
            return ""
        data = Path(feed).read_bytes().split(b"\x1a")[0].replace(b"\r\n", b"\n")
        if "base64 -d |" in command:
            data = base64.b64decode(data, validate=True)
        if "sha256sum" in command:
            return hashlib.sha256(data + b"\r" * getattr(self, "changes_streams", False)).hexdigest() + "  -"
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            assert t.getnames() == MINE and all(t.extractfile(n).read() == LINES for n in MINE)
        self.data = "the owner's"
        if self.erased:
            self.wifi, self.kiosk, self.owner, self.store, self.props = *self.saved[:4], dict(self.saved[4])
        return ""

    def shell(self, c):
        lineage = self.running() not in ("stock", "first")
        if c.startswith("getprop "):
            return {"ro.product.device": "amber" if lineage else "msm8x53_som", "sys.boot_completed": "1",
                    "ro.echo.release": self.running() if lineage else "", "ro.boot.slot_suffix": f"_{self.active}",
                    "ro.product.model": "Smart Display 8", "ro.crypto.state": self.crypto, "ro.build.fingerprint":
                        "x" if lineage else "a/OIMK.211005.001/7795499:userdebug/k"}.get(c[8:], self.props.get(c[8:], ""))
        if c in ("stop", "start"):
            self.stopped = c == "stop"
            return ""
        if c.startswith("cd /data && find ."):
            assert self.stopped, "Android still writes"
            return str(len(MINE))
        if c.startswith("du -sk /data"):
            return "2048\t/data"
        if "-delete" in c:
            assert self.stopped, "Android still writes"
            self.data, self.wifi, self.kiosk, self.owner = "half", None, False, False
            return ""
        if c.startswith("restorecon"):
            return ""
        if c == "wm size":
            return f"Physical size: {self.screen}"
        if c == "id -u":
            return "0" if self.root else "2000"
        if m := re.fullmatch(r"setprop (persist\S+) (\S+)", c):
            self.props[m[1]] = m[2]
            return ""
        if c == "pm path org.lineageos.updater":
            return "package:/system/app/KioskUpdater.apk" if self.updater else ""
        if c.startswith("pm path"):
            return "package:/data/app/me.jxl.kiosk_satellite" if self.kiosk else ""
        if c.startswith("ip -4 addr"):
            return "    inet 192.0.2.7/24 brd 192.0.2.255 scope global wlan0"
        if c == "echo_service wifi status":
            return f"connected to {self.wifi}, 5745 MHz, -42 dBm, {self.address}" if self.wifi and self.wifi_on else "on, not connected"
        if m := re.fullmatch(r"echo_service wifi connect '(.*?)'(?: '(.*)')?", c):
            if self.networks.get(m[1]) == m[2]:
                self.wifi = m[1]
            return ""
        if c == "echo_service status":
            return "Kiosk Satellite: " + (("2026.12.37" + (", device owner" if self.owner else ", not the device owner")) if self.kiosk
                                          else "not installed")
        if c.startswith("bootctl"):
            return "rc=0"
        if c == "cat /sys/block/mmcblk0/size":
            return str(self.chip)
        if c.startswith("sync; echo 3"):
            return ""
        if m := re.search(r"of=/data/local/tmp/lenlin-table bs=512 skip=(\d+) count=(\d+)", c):
            self.files["/data/local/tmp/lenlin-table"] = self.sectors(int(m[1]), int(m[2]))
            return ""
        if m := re.match(r"dd if=(\S+) of=/dev/block/mmcblk0 bs=512 seek=(\d+)", c):
            self.write(self.files[m[1]], int(m[2]))
            return ""
        if c == "setprop ctl.start echo_ks_install":
            self.starts = getattr(self, "starts", 0) + 1
            if not self.installing:
                self._service()
            return ""
        if m := re.fullmatch(r"svc wifi (enable|disable)", c):
            self.wifi_on = m[1] == "enable"
            return ""
        if c.startswith("cat /data/local/tmp/lenlin-wifi > /data/misc/apexdata"):
            assert not self.wifi_on, "Android would write over it"
            self.store = self.files["/data/local/tmp/lenlin-wifi"].decode()
            return ""
        if c == "pryond status":
            ok = "/data/pryon/lib/libpryon.so" in self.files
            return '{"event":"hello","available":%s,"missing":[]}' % ("true" if ok else "false")
        if m := re.fullmatch(r"echo_service time sync \d+ '(.*)'", c):
            self.props["persist.sys.timezone"] = m[1]
            return ""
        if c.startswith(("echo_service time", "am start", "device_config", "chmod", "rm ", "mkdir")):
            return ""
        raise AssertionError(f"the pretend display does not know: {c}")

    def sectors(self, first, count):
        if first == 0:
            data = self.table[0]
        elif first == self.disk - SECTORS_SPARE:
            data = self.table[1]
        else:
            assert first == self.chip - SECTORS_SPARE, f"read at {first}"
            data = self.tail
        return data[:count * 512]

    def write(self, data, sector):
        if sector == 0:
            self.table[0] = data
        elif sector == self.disk - SECTORS_SPARE:
            self.table[1] = data
        else:
            self.forbidden.append(f"write at {sector}")

    def fastboot(self, args):
        if args[0] == "devices":
            return "".join(f"{s}\tfastboot\n" for m, s in self.seen() if m == Mode.FASTBOOT)
        serial, args = args[1], [str(a) for a in args[2:]]
        if not self.plugged or self.mode != Mode.FASTBOOT or serial != SERIAL:
            raise subprocess.TimeoutExpired("fastboot", 5)
        if args[0] == "getvar":
            name = args[1]
            if name == "at-vboot-state":
                if self.bootloader == "2018, says locked":      # issue 13
                    return f"(bootloader) avb-locked={int(self.locked)}\n"
                if self.bootloader == "2018":
                    return f"(bootloader) at-perm-attr-hash={self.hash}\n"
                return f"(bootloader) avb-locked={int(self.locked)}\n(bootloader) at-perm-attr-hash={self.hash}\n"
            text = {"product": "msm8x53", "current-slot": self.active, "unlocked": "no" if self.locked else "yes",
                    "slot-successful:a": "yes" if self.good["a"] else "no",
                    "slot-successful:b": "yes" if self.good["b"] else "no"}.get(name)
            if name.startswith("partition-size:"):
                text = hex(self.size(name[15:]))
            return f"{name}: {text}\nFinished."
        if args[0] == "flash":
            name = args[1]
            data = Path(args[2]).read_bytes()
            if not re.fullmatch(r"(system|vendor|oem|boot|vbmeta)_[ab]", name) or len(data) > self.size(name):
                self.forbidden.append(" ".join(args))
            if self.locked:
                self.forbidden.append("flash while locked")
            self.parts[name] = "stock" if b"stock" in data else data.decode().split()[0]
            if b"stock" in data and not self.old_layout():
                self.forbidden.append("Lenovo's system in the new partitions")
            return "OKAY"
        if args == ["erase", "userdata"]:
            self.saved = getattr(self, "saved", None) or (self.wifi, self.kiosk, self.owner, self.store, dict(self.props))
            self.erased, self.wifi, self.kiosk, self.owner, self.data = True, None, False, False, "fresh"
            self.files.clear()
            self.props.clear()
            self.__dict__.pop("online", None)
            return "OKAY"
        if args[0] == "set_active":
            self.active = args[1]
            self.good[args[1]] = False
            return "OKAY"
        if args == ["reboot"]:
            self.start()
            return "OKAY"
        if args == ["oem", "at-unlock-vboot", "default_credential"]:
            self.locked = False
            return "OKAY"
        if args == ["oem", "at-lock-vboot"]:
            if set(self.parts.values()) != {"stock"} or not self.old_layout() or self.data != "fresh":
                self.forbidden.append("locked with something else than Lenovo's system")
            self.locked = True
            return "OKAY"
        self.forbidden.append(" ".join(args))
        return "OKAY"

    def helper(self, args):
        """What runs through uv: the unlock script and edl."""
        text = " ".join(args)
        if "at_auth_unlock.py" in text:
            if self.mode != Mode.FASTBOOT or not self.plugged:
                raise CommandFailed(["uv"], Result(1, "no device"))
            if self.bootloader.startswith("2018"):
                raise CommandFailed(["uv"], Result(1, "at-get-vboot-unlock-challenge: unknown command"))
            self.locked = False
            return ""
        if "edl.py" not in text:
            return ""
        if self.mode != Mode.EDL or not self.plugged:
            raise CommandFailed(["edl"], Result(1, "no device"))
        at = next(i for i, a in enumerate(args) if a.endswith("edl.py"))
        what, *rest = args[at + 1:]
        if what == "rs":
            data = self.sectors(int(rest[0]), int(rest[1]))
            Path(rest[2]).write_bytes(data[:int(rest[1]) * 512])
        elif what == "ws":
            self.write(Path(rest[1]).read_bytes(), int(rest[0]))
        elif what == "r":
            with open(rest[1], "wb") as f:
                f.truncate(self.size(rest[0]) // 512 * backup.SECTOR)
        else:
            self.forbidden.append(text)
        return ""


class Runner:
    """Runs commands on the pretend display. `strike` breaks the n-th one that is not only looking."""

    def __init__(self, display, fault=None, at=None):
        self.display, self.fault, self.at, self.count = display, fault, at, 0
        self.log: list = []

    def run(self, args, *, check=True, timeout=60, env=None, log_output=True, hide=(), save=None, feed=None):
        args = [str(a) for a in args]
        self.log.append(" ".join(hidden(args, hide)))
        d, tool = self.display, Path(args[0]).name
        looking = args[1:2] in (["devices"], ["kill-server"])
        d.sleep(0.05)
        garbled = False
        if not looking:
            self.count += 1
            if self.count == self.at:
                done = self._strike(args)
                garbled = done == "garbled"
        try:
            if save or feed:
                out = d.stream(args[1:], save, feed, garbled)
            else:
                out = d.adb(args[1:]) if tool == "adb" else d.fastboot(args[1:]) if tool == "fastboot" else d.helper(args[1:])
        except CommandFailed as e:
            if check:
                raise
            return e.result
        return Result(0, "\x00\ufffd<<<not what was asked>>>\n\n" if garbled else out)

    def _strike(self, args):
        d = self.display
        if self.fault == "cable_out":
            d.plugged = False
        elif self.fault == "power_cut":
            if "flash" in args[:4]:
                d.parts[args[args.index("flash") + 1]] = "half"
            m = re.search(r"of=/dev/block/mmcblk0 bs=512 seek=(\d+)", args[-1])
            if m:
                d.write(b"\0" * 600, int(m[1]))
            d.power_cut()
            raise CommandFailed(args, Result(1, "device not found"))
        elif self.fault == "timeout":
            raise subprocess.TimeoutExpired(args, 5)
        elif self.fault == "garbage":       # it was done, and only the answer is garbled
            return "garbled"
        elif self.fault == "disk_full":
            raise OSError(errno.ENOSPC, "No space left on device")
        elif self.fault == "blocked":
            raise PermissionError(errno.EACCES, "Access is denied")
        elif self.fault == "computer_slept":
            d.sleep(7200)
        elif self.fault == "other_device":
            d.phone = True
        elif self.fault == "wrong_mode":
            d.clumsy = True
        return None


class Person:
    """The screen, and the person in front of it."""

    def __init__(self, display, answers=None):
        self.display, self.answers = display, dict(answers or {})
        self.lines: list = []
        self.boxes: list = []
        self.asked: list = []
        self.working = []       # what it is busy with, innermost last

    @property
    def text(self):
        return "\n".join(self.lines)

    def say(self, text, log=True):
        self.lines.append(text)
        if "Unplug every one except" in text or "Unplug it" in text:
            if not self.display.phone:
                self.display.plugged = False
            self.display.phone = False

    keep = alert = title = intro = status = say

    def ok(self, text):
        self.finished = getattr(self, "finished", []) + [text]
        self.say(text)

    def clear_status(self):
        pass

    def redraw(self):
        pass

    def section(self, title, lines):
        self.lines += [title, *lines]

    def screen(self, titles, current, done, skipped=frozenset()):
        self.lines.append(f"[{current}/{len(titles)}] {titles[current - 1] if current <= len(titles) else 'all done'}")
        self.titles = titles

    def failure(self, what, action):
        self.lines.append(f"{what}\nThe display is not broken")
        self.physical(action)

    def physical(self, text):
        self.lines.append(f"[box] {text}")
        self.boxes.append(text)
        d = self.display
        if "USB cable" in text or "unplug the display's power" in text.lower():
            d.plugged = True
        wanted = None
        if "**EDL mode**" in text:
            wanted = Mode.EDL
        elif "**fastboot mode**" in text and (not text.startswith("Plug the display's USB") or
                                              (d.mode == Mode.NONE and not d.next)):
            wanted = Mode.FASTBOOT
        if wanted:
            if d.__dict__.pop("clumsy", False):
                wanted = Mode.EDL if wanted == Mode.FASTBOOT else Mode.FASTBOOT
            d.buttons(wanted)
        elif "Hold no buttons" in text and (d.mode != Mode.ADB or text.startswith("Unplug")):
            d.start()
        elif "Choose your Wi-Fi" in text:
            d.wifi = "HomeNet"

    @contextlib.contextmanager
    def busy(self, text, interval=3.0):
        self.lines.append(f"[busy] {text}")
        self.working.append(text)
        try:
            yield Job()
        finally:
            self.working.pop()

    def ask(self, text, log_answer=True):
        self.lines.append(f"[ask] {text}")
        self.asked.append(text)
        if self.working:        # the real spinner is drawn over the place where the answer is typed
            self.display.forbidden.append(f"asked while busy: {self.working[-1]}: {text}")
        self.display.sleep(5)
        for part, answer in self.answers.items():
            if part in text:
                if isinstance(answer, list):
                    return answer.pop(0) if answer else ""
                return answer
        return ""

    ask_secret = ask


class Job:
    def note(self, *_):
        pass

    done = pause = note


def context(display, root, answers=None, fault=None, at=None) -> Context:
    ctx = Context(runner=Runner(display, fault, at), ui=Person(display, answers), paths=Paths(root),
                  sleep=display.sleep, clock=display.clock,
                  usb_scan=lambda: [(1, 1)] if (Mode.EDL, SERIAL) in display.seen() else [])
    ctx.state["tools"] = Tools(adb=Path("adb"), fastboot=Path("fastboot"))
    return ctx


__all__ = ["Display", "Mode", "Person", "Runner", "SERIAL", "context"]
