"""Partition tables as a display has them, with IDs of our own."""
import struct
import zlib

DISK = 7405568


def make(layout, disk=DISK, spare_flags=True, swapped=False) -> tuple:
    """`disk` is the size the table was made for. Without `spare_flags` the second copy has none of the
    bootloader's flags, as on displays whose bootloader keeps them in the first copy only. With `swapped` the
    first copy has the IDs of each slot a and b pair exchanged, which the 10" display's bootloader does on a slot change."""
    entries = b""
    for number, (name, first, last) in enumerate(layout, 1):
        entries += (bytes([number]) * 16 + bytes([200, number]) * 8 + struct.pack("<QQQ", first, last, number << 48)
                    + name.encode("utf-16le").ljust(72, b"\0"))
    entries = entries.ljust(128 * 128, b"\0")

    plain = entries
    if not spare_flags:
        plain = b"".join(entries[i:i + 54] + bytes(2) + entries[i + 56:i + 128] for i in range(0, len(entries), 128))
    if swapped:
        at = {name: number * 128 for number, (name, _, _) in enumerate(layout)}
        entries = bytearray(entries)
        for name, one in at.items():
            if name.endswith("_a") and name[:-2] + "_b" in at:
                two = at[name[:-2] + "_b"]
                entries[one + 16:one + 32], entries[two + 16:two + 32] = entries[two + 16:two + 32], entries[one + 16:one + 32]
        entries = bytes(entries)

    def header(mine, other, where, entries):
        head = struct.pack("<8sIIIIQQQQ16sQIII", b"EFI PART", 0x10000, 92, 0, 0, mine, other, 34, disk - 34, b"D" * 16,
                           where, 128, 128, zlib.crc32(entries))
        return (head[:16] + struct.pack("<I", zlib.crc32(head)) + head[20:]).ljust(512, b"\0")
    return b"\0" * 510 + b"\x55\xaa" + header(1, disk - 1, 2, entries) + entries, plain + header(disk - 1, 1, disk - 33, plain)
