"""The display's partition table, with the other system's space given to this one.

A table is never written from a file. The bootloader changes it each time it
changes the active slot, so this takes the display's own and only moves the
partitions of both systems and of user storage. All others, with the
bootloader, the keys and the factory data, stay where they are. Displays come
with one of two layouts, and any other is refused. Only the end of user storage
differs between displays, where it is the last partition.
"""
from __future__ import annotations

import struct
import zlib
from typing import NamedTuple

SECTOR = 512
MB = 2048  # sectors
TABLE = 34 * SECTOR  # the first copy, with the sector before it
SPARE = 33 * SECTOR  # the second copy, with its header last


class Refused(Exception):
    pass


class Part(NamedTuple):
    name: str
    first: int
    last: int
    identity: bytes  # its two IDs and its flags


class Layout(NamedTuple):
    old: list
    new: dict


def packed(start: int, *sizes) -> dict:
    """Partitions one after the other, from a sector on."""
    found = {}
    for name, size in sizes:
        found[name] = (start, start + size - 1)
        start += size
    return found


# What is left of the other system: the bootloader wants a partition of each name.
SMALL = packed(160 * MB, ("system_a", 128), ("vendor_a", 128), ("oem_a", 128), ("vbmeta_a", 128), ("vbmeta_b", 128))

LAYOUTS = {
    "userdata in the middle": Layout([
        ("persist", 40, 16423), ("modem_a", 16424, 81959), ("modem_b", 81960, 147495), ("drm_a", 147496, 155687),
        ("drm_b", 155688, 163879), ("bluetooth_a", 163880, 164903), ("bluetooth_b", 164904, 165927),
        ("sbl1_a", 165928, 166951), ("sbl1_b", 166952, 167975), ("aboot_a", 167976, 170023),
        ("aboot_b", 170024, 172071), ("rpm_a", 172072, 173095), ("rpm_b", 173096, 174119), ("tz_a", 174120, 178215),
        ("tz_b", 178216, 182311), ("devcfg_a", 182312, 182823), ("devcfg_b", 182824, 183335),
        ("modemst1", 183336, 186407), ("modemst2", 186408, 189479), ("misc", 189480, 191527), ("fsc", 191528, 191529),
        ("ssd", 191536, 191551), ("DDR", 191552, 191615), ("fsg", 191616, 194687), ("sec", 194688, 194719),
        ("boot_a", 194720, 260255), ("boot_b", 260256, 325791), ("system_a", 325792, 1374367),
        ("system_b", 1374368, 2422943), ("vbmeta_a", 2422944, 2423071), ("vbmeta_b", 2423072, 2423199),
        ("vendor_a", 2423200, 2685343), ("vendor_b", 2685344, 2947487), ("oem_a", 2947488, 3971487),
        ("oem_b", 3971488, 4995487), ("oem_bootloader_a", 4995488, 5003679), ("oem_bootloader_b", 5003680, 5011871),
        ("factory", 5011872, 5077407), ("factory_bootloader", 5077408, 5110175), ("userdata", 5110176, 7315335),
        ("devinfo", 7315336, 7317383), ("keystore", 7317384, 7318407), ("config", 7318408, 7319431),
        ("cmnlib_a", 7319432, 7321479), ("cmnlib_b", 7321480, 7323527), ("dsp_a", 7323528, 7356295),
        ("dsp_b", 7356296, 7389063), ("limits", 7389064, 7389127), ("dip", 7389128, 7391175),
        ("syscfg", 7391176, 7392199), ("mcfg", 7392200, 7400391), ("keymaster_a", 7400392, 7402439),
        ("keymaster_b", 7402440, 7404487), ("apdp", 7404488, 7404999), ("msadp", 7405000, 7405511),
        ("dpo", 7405512, 7405534),
    ], {**SMALL, **packed(161 * MB, ("vendor_b", 128 * MB), ("userdata", 2150 * MB)),
        **packed(2496 * MB, ("system_b", 768 * MB), ("oem_b", 307 * MB))}),
    "userdata at the end": Layout([
        ("persist", 40, 16423), ("modem_a", 16424, 81959), ("modem_b", 81960, 147495), ("drm_a", 147496, 155687),
        ("drm_b", 155688, 163879), ("bluetooth_a", 163880, 164903), ("bluetooth_b", 164904, 165927),
        ("sbl1_a", 165928, 166951), ("sbl1_b", 166952, 167975), ("aboot_a", 167976, 170023),
        ("aboot_b", 170024, 172071), ("rpm_a", 172072, 173095), ("rpm_b", 173096, 174119), ("tz_a", 174120, 178215),
        ("tz_b", 178216, 182311), ("devcfg_a", 182312, 182823), ("devcfg_b", 182824, 183335),
        ("modemst1", 183336, 186407), ("modemst2", 186408, 189479), ("misc", 189480, 191527), ("fsc", 191528, 191529),
        ("ssd", 191536, 191551), ("DDR", 191552, 191615), ("fsg", 191616, 194687), ("sec", 194688, 194719),
        ("boot_a", 194720, 260255), ("boot_b", 260256, 325791), ("system_a", 325792, 1374367),
        ("system_b", 1374368, 2422943), ("vbmeta_a", 2422944, 2423071), ("vbmeta_b", 2423072, 2423199),
        ("vendor_a", 2423200, 2685343), ("vendor_b", 2685344, 2947487), ("oem_bootloader_a", 2947488, 2955679),
        ("oem_bootloader_b", 2955680, 2963871), ("factory", 2963872, 3029407),
        ("factory_bootloader", 3029408, 3062175), ("devinfo", 3062176, 3064223), ("keystore", 3064224, 3065247),
        ("config", 3065248, 3066271), ("cmnlib_a", 3066272, 3068319), ("cmnlib_b", 3068320, 3070367),
        ("dsp_a", 3070368, 3103135), ("dsp_b", 3103136, 3135903), ("limits", 3135904, 3135967),
        ("dip", 3135968, 3138015), ("syscfg", 3138016, 3139039), ("mcfg", 3139040, 3147231),
        ("keymaster_a", 3147232, 3149279), ("keymaster_b", 3149280, 3151327), ("apdp", 3151328, 3151839),
        ("msadp", 3151840, 3152351), ("dpo", 3152352, 3152367), ("oem_a", 3152368, 4176367),
        ("oem_b", 4176368, 5200367), ("userdata", 5200368, 7405527),
    ], {**SMALL, **packed(161 * MB, ("vendor_b", 128 * MB), ("system_b", 768 * MB), ("oem_b", 307 * MB)),
        "userdata": (3152368, 7405527)}),
}


def _ending(last: int) -> Layout:
    """The layout with user storage at the end, which goes on to another sector. All else is the same."""
    end = LAYOUTS["userdata at the end"]
    (name, first, _), (new_first, _) = end.old[-1], end.new["userdata"]
    return Layout([*end.old[:-1], (name, first, last)], {**end.new, name: (new_first, last)})


# Some 10-inch displays: to the last sector a table can use.
LAYOUTS["userdata to the last sector"] = _ending(7405534)


def _layouts(now: list) -> list:
    """The layouts to look for in a display's partitions. User storage may go on further than in the known ones:
    that depends on the storage chip. Its end stays where it is, and the table's check has it inside the disk."""
    known = list(LAYOUTS.values())
    if now and now[-1][0] == "userdata" and now[-1][2] > LAYOUTS["userdata at the end"].old[-1][2]:
        known.append(_ending(now[-1][2]))
    return known


def _check(head: bytes, entries: bytes) -> None:
    size, crc = struct.unpack_from("<II", head, 12)
    if head[:8] != b"EFI PART" or size != 92 or zlib.crc32(head[:16] + bytes(4) + head[20:size]) != crc:
        raise Refused("a partition table header is damaged")
    if struct.unpack_from("<III", head, 80) != (128, 128, zlib.crc32(entries)):
        raise Refused("the partition table is damaged")


def _no_ids(entries: bytes) -> bytes:
    """Without the IDs, and the bootloader's flags for the slots. Some displays keep those in the first copy only."""
    return b"".join(entries[at + 32:at + 54] + entries[at + 56:at + 128] for at in range(0, len(entries), 128))


def _alike(one: bytes, other: bytes) -> bool:
    """Whether two lists have the same partitions, whatever slot is active. The bootloader also swaps the
    IDs of a partition's two slots when it changes the active one, and not always in both copies."""
    def ids(entries: bytes) -> dict:
        return {entries[at + 56:at + 128].decode("utf-16le", "replace").rstrip("\0"): entries[at:at + 32]
                for at in range(0, len(entries), 128) if entries[at:at + 16] != bytes(16)}
    first, second = ids(one), ids(other)
    if len(one) != len(other) or any(one[at + 32:at + 48] != other[at + 32:at + 48] or one[at + 56:at + 128] !=
                                     other[at + 56:at + 128] for at in range(0, len(one), 128)):
        return False
    for name, mine in first.items():
        twin = name[:-2] + {"_a": "_b", "_b": "_a"}.get(name[-2:], "?")
        swapped = twin in first and (second.get(name), second.get(twin)) == (first[twin], mine)
        if second.get(name) != mine and not swapped:
            return False
    return _no_ids(one) == _no_ids(other)


def same(one: bytes, other: bytes) -> bool:
    """Whether two first copies have the same partitions."""
    return len(one) == len(other) == TABLE and _alike(one[2 * SECTOR:], other[2 * SECTOR:])


def spare_sector(main: bytes, disk: int) -> int:
    """Where the second copy starts, on a disk of so many sectors. The first copy says it: some
    displays have a bigger storage chip than their table was made for. At its end is another table,
    with other places for the partitions, which the bootloader looks after. It is left alone."""
    if len(main) != TABLE:
        raise Refused("the partition table was not read whole")
    head, entries = main[SECTOR:2 * SECTOR], main[2 * SECTOR:]
    _check(head, entries)
    mine, other = struct.unpack_from("<QQ", head, 24)
    start = other - SPARE // SECTOR + 1
    end = max(struct.unpack_from("<Q", entries, at + 40)[0] for at in range(0, len(entries), 128))
    if mine != 1 or not end < start or other >= disk:
        raise Refused("the partition table does not fit this disk")
    return start


def read_table(main: bytes, spare: bytes) -> list:
    """The partitions of a table whose two copies are whole and agree."""
    if len(main) != TABLE or len(spare) != SPARE:
        raise Refused("the partition table was not read whole")
    first, second = main[SECTOR:2 * SECTOR], spare[-SECTOR:]
    entries = main[2 * SECTOR:]
    _check(first, entries)
    _check(second, spare[:-SECTOR])
    # Each header names its own sector and the other's, then the disk.
    here, there = struct.unpack_from("<QQ", first, 24), struct.unpack_from("<QQ", second, 24)
    if here != there[::-1] or first[40:72] != second[40:72] or not _alike(entries, spare[:-SECTOR]):
        raise Refused("the two copies of the partition table differ")
    found = []
    for at in range(0, len(entries), 128):
        entry = entries[at:at + 128]
        if entry[:16] != bytes(16):
            found.append(Part(entry[56:].decode("utf-16le").rstrip("\0"), *struct.unpack_from("<QQ", entry, 32),
                              entry[:32] + entry[48:56]))
    return found


def _moved(layout: Layout, slot: str) -> dict:
    """Where the partitions go when `slot` keeps the system. LAYOUTS has it for slot b."""
    if slot == "b":
        return layout.new
    other = {"_a": "_b", "_b": "_a"}
    return {name[:-2] + other[name[-2:]] if name[-2:] in other else name: at for name, at in layout.new.items()}


def is_done(main: bytes, spare: bytes) -> str | None:
    """The slot a table was already changed for, or None."""
    now = [(p.name, p.first, p.last) for p in read_table(main, spare)]
    for layout in _layouts(now):
        for slot in "ab":
            new = _moved(layout, slot)
            if now == [(n, *new.get(n, (f, l))) for n, f, l in layout.old]:
                return slot
    return None


def new_table(main: bytes, spare: bytes, slot: str) -> tuple:
    """Both copies of the display's own table, with our partitions moved."""
    now = [(p.name, p.first, p.last) for p in read_table(main, spare)]
    new = next((_moved(layout, slot) for layout in _layouts(now) if layout.old == now), None)
    if new is None:
        raise Refused("this display is already repartitioned" if is_done(main, spare)
                      else "this display's partitions are not in a layout this tool knows")
    return _with(main, spare, new)


def old_table(main: bytes, spare: bytes) -> tuple:
    """The way back: both copies of the display's own table, with Lenovo's partitions."""
    now = [(p.name, p.first, p.last) for p in read_table(main, spare)]
    for layout in _layouts(now):
        if now == layout.old:
            return main, spare
        for slot in "ab":
            new = _moved(layout, slot)
            if now == [(n, *new.get(n, (f, l))) for n, f, l in layout.old]:
                return _with(main, spare, {n: (f, l) for n, f, l in layout.old})
    raise Refused("this display's partitions are not in a layout this tool knows")


def _with(main: bytes, spare: bytes, new: dict) -> tuple:
    """Both copies, with the partitions in `new` at other places."""
    entries = bytearray(main[2 * SECTOR:])
    for at in range(0, len(entries), 128):
        name = entries[at + 56:at + 128].decode("utf-16le").rstrip("\0")
        if name in new:
            struct.pack_into("<QQ", entries, at + 32, *new[name])

    def header(old: bytes) -> bytes:
        head = bytearray(old)
        struct.pack_into("<I", head, 88, zlib.crc32(entries))
        struct.pack_into("<I", head, 16, 0)
        struct.pack_into("<I", head, 16, zlib.crc32(head[:92]))
        return bytes(head)
    return main[:SECTOR] + header(main[SECTOR:2 * SECTOR]) + bytes(entries), bytes(entries) + header(spare[-SECTOR:])
