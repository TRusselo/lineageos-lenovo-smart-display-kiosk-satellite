"""lenlin restore: from LineageOS, also a repartitioned one, back to Lenovo's own system, locked."""
import hashlib
import struct
import zipfile

import pytest

from lenlin import backup, table
from lenlin.modes import Mode
from tests.display import Display
from tests.gpt import CHIP, filled, make

YES = {"Type restore": "restore"}
MIDDLE, END, LAST = "userdata in the middle", "userdata at the end", "userdata to the last sector"


def vbmeta(flags=0, signed=5):
    head = bytearray(b"AVB0".ljust(256, b"\0"))
    struct.pack_into(">I", head, 28, signed)
    struct.pack_into(">I", head, 120, flags)
    return bytes(head) + b" stock"


@pytest.fixture
def copy(tmp_path, monkeypatch):
    """A copy of Lenovo's system, made while slot `active` was in use."""
    def go(layout=MIDDLE, active="b", swapped=False, whole=False, **files):
        parts = tmp_path / "work" / "lenovo-system" / "partitions"
        parts.mkdir(parents=True, exist_ok=True)
        old = table.LAYOUTS[layout].old
        main = bytearray((make(filled(old), CHIP, swapped=swapped) if whole else make(old, swapped=swapped))[0])
        for at in range(1024, len(main), 128):
            name = main[at + 56:at + 128].decode("utf-16le").rstrip("\0")
            if name in ("boot_a", "boot_b"):
                main[at + 54] = 0x77 if name[-1] == active else 0x73
        content = {f"{p}_{s}": f"stock {p}_{s}".encode() for p in ("system", "vendor", "oem", "boot") for s in "ab"}
        content |= {"vbmeta_a": vbmeta(), "vbmeta_b": vbmeta(), "persist": b"mine", "gpt_main0": bytes(main)} | files
        for name, data in content.items():
            (parts / f"{name}.bin").write_bytes(data)
        (parts.parent / "SHA256SUMS").write_text("".join(
            f"{hashlib.sha256(d).hexdigest()}  {n}.bin\n" for n, d in content.items()))
        sizes = {n: len(d) for n, d in content.items()}
        monkeypatch.setattr(backup, "_expected", lambda parts: sizes)
        return parts.parent
    return go


def repartitioned(layout=MIDDLE, slot="b", **k):
    d = Display("lineage", slot=slot, layout=layout, **k)
    d.table = list(table.new_table(*d.table, slot))
    return d


def is_stock(ctx, d, slot="b"):
    assert ctx.code == 0, ctx.ui.text
    assert d.forbidden == [] and d.old_layout() and set(d.parts.values()) == {"stock"}
    assert d.locked and d.active == slot and d.data == "fresh"


@pytest.mark.parametrize("layout", [MIDDLE, END, LAST])
@pytest.mark.parametrize("slot", "ab")
def test_a_repartitioned_display_gets_its_old_table_and_system_back(setup, copy, layout, slot):
    copy(layout)
    d = repartitioned(layout, slot)
    ctx = setup(d, YES, command="restore")
    is_stock(ctx, d)
    assert d.table == list(make(table.LAYOUTS[layout].old)), "the display's own table, only moved back"


@pytest.mark.parametrize("slot", "ab")
def test_a_table_made_for_a_bigger_chip_comes_back_too(setup, copy, slot):
    copy(END, whole=True)
    d = repartitioned(END, slot, chip=CHIP, whole=True)
    is_stock(setup(d, YES, command="restore"), d)
    assert d.table == list(make(filled(table.LAYOUTS[END].old), CHIP))


def test_a_bigger_chip_keeps_the_table_at_its_end(setup, copy):
    copy(END, swapped=True)
    d = repartitioned(END, "a", chip=7634944)
    tail = d.tail
    is_stock(setup(d, YES, command="restore"), d)
    assert d.tail == tail


def test_an_old_table_is_not_written_again(setup, copy):
    copy()
    d = Display("lineage")
    ctx = setup(d, YES, command="restore")
    is_stock(ctx, d)
    assert not any(" ws " in c for c in ctx.runner.log)


def test_only_what_the_installer_wrote_is_written(setup, copy):
    copy()
    ctx = setup(repartitioned(), YES, command="restore")
    flashed = [c.split(" flash ")[1].split()[0] for c in ctx.runner.log if " flash " in c]
    assert sorted(flashed) == sorted(f"{p}_{s}" for p in ("system", "vendor", "oem", "boot", "vbmeta") for s in "ab")


def test_nothing_happens_without_the_word(setup, copy):
    copy()
    d = repartitioned()
    before = list(d.table)
    ctx = setup(d, command="restore")
    assert ctx.code == 1 and d.table == before and not d.erased and "Nothing was changed" in ctx.ui.text
    assert "not been tried on a real display" in ctx.ui.text, "said before the question"


@pytest.mark.parametrize("files,word", [
    ({"vbmeta_a": vbmeta(flags=1)}, "verification"), ({"vbmeta_b": vbmeta(signed=0)}, "signed")])
def test_a_copy_that_is_not_lenovos_is_refused(setup, copy, files, word):
    copy(**files)
    d = repartitioned()
    ctx = setup(d, YES, command="restore")
    assert ctx.code == 1 and word in ctx.ui.text and not d.erased and d.mode == Mode.ADB


def test_a_damaged_or_missing_copy_is_refused(setup, copy):
    folder = copy()
    (folder / "partitions/system_a.bin").write_bytes(b"stock system_X")
    d = repartitioned()
    ctx = setup(d, YES, command="restore")
    assert ctx.code == 1 and "system_a" in ctx.ui.text and not d.erased
    (folder / "partitions/gpt_main0.bin").unlink()
    ctx = setup(d, YES, command="restore")
    assert ctx.code == 1 and not d.erased and "lenlin restore FOLDER" in ctx.ui.text


def test_a_damaged_part_that_is_not_needed_does_not_matter(setup, copy):
    folder = copy()
    (folder / "partitions/persist.bin").unlink()
    d = repartitioned()
    is_stock(setup(d, YES, command="restore"), d)


@pytest.mark.parametrize("why", ["layout", "disk"])
def test_the_copy_of_another_display_is_refused(setup, copy, why):
    folder = copy(END if why == "layout" else MIDDLE)
    if why == "disk":
        f = folder / "partitions/gpt_main0.bin"
        data = f.read_bytes()
        f.write_bytes(data[:512 + 56] + b"E" * 16 + data[512 + 72:])
        lines = [x for x in (folder / "SHA256SUMS").read_text().splitlines() if "gpt" not in x]
        lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  gpt_main0.bin")
        (folder / "SHA256SUMS").write_text("\n".join(lines))
    d = repartitioned()
    before = list(d.table)
    ctx = setup(d, YES, command="restore")
    assert ctx.code == 1 and "another display" in ctx.ui.text and d.table == before and not d.erased


def test_unknown_partitions_are_refused(setup, copy):
    copy()
    d = Display("lineage")
    d.table = list(make([("persist", 40, 16423), ("boot_a", 16424, 81959), ("userdata", 81960, 200000)]))
    before = list(d.table)
    ctx = setup(d, YES, command="restore")
    assert ctx.code == 1 and d.table == before and d.forbidden == []


def test_a_zip_of_the_first_project_works(setup, copy, tmp_path):
    folder = copy()
    packed = tmp_path / "display.zip"
    with zipfile.ZipFile(packed, "w") as z:
        for f in folder.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(folder).as_posix())
    folder.rename(tmp_path / "gone")
    d = repartitioned()
    is_stock(setup(d, YES, command="restore", argv=[str(packed)]), d)


def test_a_table_cut_in_the_writing_is_written_again_in_a_new_run(setup, copy):
    copy()
    d = repartitioned()
    ctx = setup(d, YES, command="restore")
    d.table[0] = b"\0" * 600                # the power went in the middle of the first copy
    d.parts["system_a"] = "half"
    is_stock(setup(d, YES, command="restore"), d)


def test_an_unfinished_setup_and_a_restore_do_not_mix(setup, copy, tmp_path):
    copy()
    d = repartitioned()
    work = tmp_path / "work"
    (work / "progress.json").write_text('{"done": ["tools", "find", "install"], "state": {"start": "lineage", "slot": "a", '
                                        '"table_written": "yes", "answers": {"install": true}}}')
    is_stock(setup(d, YES, command="restore"), d)
    assert not (work / "progress.json").exists()


FAULTS = ["cable_out", "power_cut", "timeout", "garbage", "computer_slept", "other_device", "wrong_mode"]


@pytest.mark.parametrize("fault", FAULTS)
def test_one_fault_anywhere_still_ends_with_lenovos_system(setup, copy, fault):
    copy()
    total = setup(repartitioned(), YES, command="restore").runner.count
    for at in range(1, total + 1):
        d = repartitioned()
        ctx = setup(d, YES, fault=fault, at=at, command="restore")
        if ctx.code:
            d.plugged, d.phone = True, False
            assert d.forbidden == [], (at, ctx.ui.text)
            ctx = setup(d, YES, command="restore")
        try:
            is_stock(ctx, d)
        except AssertionError as e:
            raise AssertionError(f"{fault} at {at}: {ctx.runner.log[-3:]}\n{e}") from None


@pytest.mark.parametrize("which", [1, 2])
@pytest.mark.parametrize("again", [False, True])
def test_the_power_fails_while_a_table_is_written(setup, copy, monkeypatch, which, again):
    """Half a table on the display. The same run goes on, or a new one does."""
    from lenlin.runner import CommandFailed, Result
    copy()
    d = repartitioned()
    real, count = d.write, [0]

    def write(data, sector):
        count[0] += 1
        if count[0] == which or again and count[0] > which:
            real(data[:600].ljust(len(data), b"\0"), sector)
            d.power_cut()
            raise CommandFailed(["edl"], Result(1, "gone"))
        real(data, sector)
    d.write = write
    ctx = setup(d, YES, command="restore")
    if again:
        assert ctx.code == 1 and d.forbidden == []
        d.write = real
        ctx = setup(d, YES, command="restore")
    is_stock(ctx, d)


def test_what_was_unpacked_is_deleted_at_the_end(setup, copy, tmp_path):
    folder = copy()
    packed = tmp_path / "display.zip"
    with zipfile.ZipFile(packed, "w") as z:
        for f in folder.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(folder).as_posix())
    setup(repartitioned(), YES, command="restore", argv=[str(packed)])
    assert packed.is_file() and folder.is_dir() and not (tmp_path / "work/lenovo-system-unpacked").exists()


def test_a_damaged_table_in_the_copy_is_refused_in_words(setup, copy):
    folder = copy()
    (folder / "partitions/gpt_main0.bin").write_bytes(b"\0" * 17408)
    ctx = setup(repartitioned(), YES, command="restore")
    assert ctx.code == 1 and "gpt_main0 is damaged" in ctx.ui.text and "our mistake" not in ctx.ui.text


def test_a_phone_is_never_restarted(setup, copy):
    copy()
    d = repartitioned()
    press, phones = d.buttons, [True]

    def buttons(mode, gap=5.0):
        if mode == Mode.FASTBOOT and phones:    # it is plugged in when the display is not there yet
            d.phone = phones.pop()
        press(mode, gap)
    d.buttons = buttons
    ctx = setup(d, YES, command="restore")
    assert not any("PHONE1" in c and "reboot" in c for c in ctx.runner.log)
    is_stock(ctx, d)


def test_a_failure_says_that_a_new_run_begins_again(setup, copy):
    copy()
    d = repartitioned()
    d.write = lambda data, sector: None         # nothing arrives
    ctx = setup(d, YES, command="restore")
    assert ctx.code == 1 and "begins again" in ctx.ui.text and "goes on at this step" not in ctx.ui.text


def test_another_model_gets_its_own_system_back_too(setup, copy):
    """The copy is from this very display, so whose model it is does not matter."""
    copy()
    d = repartitioned()
    d.hash = "the 10-inch one"
    is_stock(setup(d, YES, command="restore"), d)


@pytest.mark.parametrize("slot", "ab")
def test_a_10_inch_display_gets_lenovos_system_back(setup, copy, slot):
    copy(layout=END, swapped=True, active=slot)
    d = repartitioned(layout=END, slot=slot, chip=7634944, swapped=True)
    d.hash = "d297f657599cca07f365a13dfa8d3ec6"
    is_stock(setup(d, YES, command="restore"), d, slot)
