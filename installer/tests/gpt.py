"""Partition tables as a display has them, with IDs of our own."""
import struct
import zlib

DISK = 7405568
CHIP = 7634944      # a bigger storage chip


def filled(old, chip=CHIP) -> list:
    """The layout with user storage at the end, on a display whose table was made for its bigger chip."""
    return [*old[:-1], ("userdata", old[-1][1], chip - 34)]


def make(layout, disk=DISK, spare_flags=True, swapped=False) -> tuple:
    """`disk` is the size the table was made for. Without `spare_flags` the second copy has none of the
    bootloader's flags, as on displays whose bootloader keeps them in the first copy only."""
    names = [name for name, *_ in layout]
    other = {"_a": "_b", "_b": "_a"}
    entries = b""
    for number, (name, first, last) in enumerate(layout, 1):
        twin = name[:-2] + other.get(name[-2:], "")
        if swapped and name[-2:] in other and twin in names:       # as after a change of the active slot
            number = names.index(twin) + 1
        entries += (bytes([number]) * 16 + bytes([200, number]) * 8 + struct.pack("<QQQ", first, last, number << 48)
                    + name.encode("utf-16le").ljust(72, b"\0"))
    entries = entries.ljust(128 * 128, b"\0")

    plain = entries
    if not spare_flags:
        plain = b"".join(entries[i:i + 54] + bytes(2) + entries[i + 56:i + 128] for i in range(0, len(entries), 128))

    def header(mine, other, where, entries):
        head = struct.pack("<8sIIIIQQQQ16sQIII", b"EFI PART", 0x10000, 92, 0, 0, mine, other, 34, disk - 34, b"D" * 16,
                           where, 128, 128, zlib.crc32(entries))
        return (head[:16] + struct.pack("<I", zlib.crc32(head)) + head[20:]).ljust(512, b"\0")
    return b"\0" * 510 + b"\x55\xaa" + header(1, disk - 1, 2, entries) + entries, plain + header(disk - 1, 1, disk - 33, plain)
