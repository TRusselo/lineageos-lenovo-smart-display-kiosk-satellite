#!/usr/bin/env python3
"""Give this system the storage of the display's other system.

    repartition-amber.py show
    repartition-amber.py write IMAGE.zip

`show` prints the display's partitions as they are and as they would be, and
writes nothing. `write` changes them, installs IMAGE.zip and ERASES user
storage: Kiosk Satellite, its settings and all files. Lenovo's own system is
gone after it. Set ADB_SERIAL when more than one device is connected.

This is optional: an image also fits the partitions Lenovo made. It only runs
on a display that already runs this system, over USB.

A partition table is never written from a file. The bootloader changes the
table each time it changes the active slot, so this reads the display's own
and only moves the partitions of the system, the other system and user
storage. All others, with the bootloader, the keys and the factory data, stay
where they are. Displays come with one of two layouts, and only the end of user
storage differs between displays; any other is refused.
"""
import os
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "installer"))
from lenlin import table  # noqa: E402,F401
from lenlin.table import (  # noqa: E402,F401
    LAYOUTS, MB, SECTOR, SPARE, TABLE, Refused, is_done, new_table, read_table, spare_sector)

IMAGES = {"vbmeta": "vbmeta_b", "boot": "boot_b", "vendor": "vendor_b", "product": "oem_b", "system": "system_b"}
DISK = "/dev/block/mmcblk0"


def image_size(head: bytes, file_size: int) -> int:
    """An image's size on the partition, unpacked when it is a sparse one."""
    if len(head) >= 28 and struct.unpack_from("<I", head)[0] == 0xED26FF3A:
        block, blocks = struct.unpack_from("<II", head, 12)
        return block * blocks
    return file_size


def too_big(sizes: dict, table: list) -> list:
    """The images that do not fit their partition."""
    room = {p.name: (p.last - p.first + 1) * SECTOR for p in table}
    return [name for name, size in sizes.items() if size > room[IMAGES[name]]]


def run(*command, data=False, seconds=60):
    done = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=seconds)
    if done.returncode:
        said = (done.stderr or done.stdout).decode(errors="replace").strip()
        raise Refused(f"{' '.join(command[:4])} failed: {said}")
    return done.stdout if data else done.stdout.decode(errors="replace").strip()


class Display:
    """A display over USB."""

    def __init__(self):
        serial = os.environ.get("ADB_SERIAL")
        self.adb = ["adb"] + (["-s", serial] if serial else [])
        self.fastboot = ["fastboot"] + (["-s", serial] if serial else [])

    def shell(self, command: str) -> str:
        return run(*self.adb, "shell", command)

    def read(self) -> tuple:
        """Both copies of the table, from the disk and not from memory."""
        self.shell("sync; echo 3 > /proc/sys/vm/drop_caches")
        sectors = int(self.shell("cat /sys/block/mmcblk0/size"))
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "table"

            def part(first: int, count: int) -> bytes:
                self.shell(f"dd if={DISK} of=/data/local/tmp/table bs=512 skip={first} count={count} 2>/dev/null")
                run(*self.adb, "pull", "/data/local/tmp/table", str(copy))
                self.shell("rm /data/local/tmp/table")
                return copy.read_bytes()
            main = part(0, TABLE // SECTOR)
            return main, part(spare_sector(main, sectors), SPARE // SECTOR)

    def has(self, main: bytes, spare: bytes) -> bool:
        try:
            return self.read() == (main, spare)
        except Refused:
            return False

    def put(self, data: bytes, sector: int) -> None:
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "table"
            copy.write_bytes(data)
            run(*self.adb, "push", str(copy), "/data/local/tmp/table")
        self.shell(f"dd if=/data/local/tmp/table of={DISK} bs=512 seek={sector} conv=notrunc,fsync 2>/dev/null; "
                   "rm /data/local/tmp/table")

    def check(self) -> None:
        run(*self.adb, "root")
        run(*self.adb, "wait-for-device")
        if self.shell("getprop ro.product.vendor.device") != "amber":
            raise Refused("this is not a Lenovo Smart Display 8 that runs this system")
        if self.shell("getprop ro.boot.slot_suffix") != "_b":
            raise Refused("the display did not start from slot B")
        if self.shell("id -u") != "0":
            raise Refused("adb has no root access")


def show(before: list, after: list) -> None:
    print(f"{'':18}{'now':>10}{'new':>10}")
    for a, b in zip(before, after):
        if (a.first, a.last) != (b.first, b.last):
            print(f"{a.name:18}{(a.last - a.first + 1) / MB:>7.0f} MB{(b.last - b.first + 1) / MB:>7.0f} MB")
    print("All other partitions stay as they are.")


def write(display: Display, image: Path, main: bytes, spare: bytes) -> None:
    new_main, new_spare = new_table(main, spare, "b")
    with zipfile.ZipFile(image) as zipped, tempfile.TemporaryDirectory(dir=image.resolve().parent) as folder:
        sizes = {}
        for name in IMAGES:
            with zipped.open(f"{name}.img") as f:
                sizes[name] = image_size(f.read(28), zipped.getinfo(f"{name}.img").file_size)
        big = too_big(sizes, read_table(new_main, new_spare))
        if big:
            raise Refused(f"{', '.join(big)} of this image does not fit the new partitions")
        for name in IMAGES:
            zipped.extract(f"{name}.img", folder)
        print("\nThis ERASES user storage: Kiosk Satellite, its settings and all files. It cannot be undone.")
        if input("Type ERASE to go on: ") != "ERASE":
            raise Refused("nothing was written")
        end = spare_sector(main, int(display.shell("cat /sys/block/mmcblk0/size")))
        # The second copy first: until the first one is written, the display still starts as before.
        display.put(new_spare, end)
        display.put(new_main, 0)
        if not display.has(new_main, new_spare):
            display.put(main, 0)
            display.put(spare, end)
            same = display.has(main, spare)
            raise Refused("the new table did not read back right. " + (
                "The old one is back; nothing changed." if same
                else "The old one did not either. DO NOT restart the display."))
        print("The new partition table is written.")
        run(*display.adb, "reboot", "bootloader")
        time.sleep(3)
        for _ in range(40):
            try:
                if run(*display.fastboot, "devices", seconds=10):
                    break
            except (Refused, subprocess.TimeoutExpired):
                pass
            time.sleep(1)
        else:
            raise Refused("the new table is written, but the display is not in fastboot. See the guide")
        for name, partition in IMAGES.items():
            print(f"writing {name}", flush=True)
            run(*display.fastboot, "flash", partition, str(Path(folder) / f"{name}.img"), seconds=600)
        run(*display.fastboot, "erase", "userdata", seconds=300)
        run(*display.fastboot, "set_active", "b")
        run(*display.fastboot, "reboot")
        print("Done. The first start takes longer.")


def main() -> None:
    if (sys.argv[1:2], len(sys.argv)) not in ((["show"], 2), (["write"], 3)):
        sys.exit(__doc__)
    try:
        display = Display()
        display.check()
        now = display.read()
        if is_done(*now):
            sys.exit("This display is already repartitioned.")
        show(read_table(*now), read_table(*new_table(*now, "b")))
        if sys.argv[1] == "write":
            write(display, Path(sys.argv[2]), *now)
    except (Refused, OSError, KeyError, zipfile.BadZipFile, subprocess.TimeoutExpired) as problem:
        sys.exit(f"Stopped: {problem}")


if __name__ == "__main__":
    main()
