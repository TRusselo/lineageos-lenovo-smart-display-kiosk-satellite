"""lenlin repartition writes nothing on another model, also one with the same partitions and screen."""
import pytest

from tests.display import Display, Mode

GO = {"Type repartition": "repartition"}


@pytest.mark.parametrize("answers", [GO, {**GO, "type erase": "erase"}])
@pytest.mark.parametrize("slot", "ab")
def test_another_model_is_refused_before_anything_is_written(setup, answers, slot):
    d = Display("lineage", slot=slot)
    d.hash = "the 10-inch one"
    before, parts = list(d.table), dict(d.parts)
    ctx = setup(d, answers, command="repartition")
    assert ctx.code == 1 and "8-inch" in ctx.ui.text and "Nothing was changed" in ctx.ui.text
    assert d.table == before and d.parts == parts and not d.erased and d.forbidden == []
    d.sleep(60)
    assert d.running() == "2026.11.1" and d.mode.name == "ADB", "LineageOS starts again by itself"


def test_a_model_that_does_not_say_what_it_is_is_refused_too(setup):
    d = Display("lineage")
    d.hash = ""
    before = list(d.table)
    ctx = setup(d, GO, command="repartition")
    assert ctx.code == 1 and d.table == before and not d.erased


def test_the_8_inch_display_goes_on(setup):
    d = Display("lineage")
    ctx = setup(d, GO, command="repartition")
    assert ctx.code == 0 and d.data == "the owner's", ctx.ui.text


def test_one_that_was_caught_by_the_old_version_is_not_told_that_nothing_changed(setup, monkeypatch):
    from lenlin import repartition
    d = Display("lineage")
    monkeypatch.setattr(repartition.ModelStep, "run", lambda self, ctx: None)
    d.hash = "the 10-inch one"
    ctx = setup(d, GO, command="repartition")
    assert ctx.code == 1 and "Nothing was changed" not in ctx.ui.text and "partitions were changed" in ctx.ui.text


# The partitions of a real 10-inch display after its repartitioning from slot a: name, first sector, sectors.
REAL_10_INCH = """system_a 591872 1572864, system_b 327680 128, vendor_a 329728 262144, vendor_b 327808 128,
oem_a 2164736 628736, oem_b 327936 128, vbmeta_a 328192 128, vbmeta_b 328064 128, userdata 3152368 4253160,
boot_a 194720 65536, boot_b 260256 65536, aboot_a 167976 2048, persist 40 16384, factory 2963872 65536,
oem_bootloader_a 2947488 8192, keystore 3064224 1024, devinfo 3062176 2048, keymaster_b 3149280 2048, dpo 3152352 16"""
TEN = "d297f657599cca07f365a13dfa8d3ec6"


@pytest.mark.parametrize("keep", [True, False])
def test_the_10_inch_display_gets_what_a_real_one_has(setup, keep):
    d = Display("lineage", layout="userdata at the end", chip=7634944, swapped=True)
    d.hash = TEN
    ctx = setup(d, GO if keep else {**GO, "type erase": "erase"}, command="repartition")
    assert ctx.code == 0 and d.forbidden == [], ctx.ui.text
    now = {p.name: (p.first, p.last - p.first + 1) for p in d.slots()}
    for line in REAL_10_INCH.replace("\n", " ").split(", "):
        name, first, count = line.split()
        assert now[name] == (int(first), int(count))
    assert (d.data == "the owner's") is keep


def test_the_10_inch_display_can_install_a_newer_version(setup):
    d = Display("lineage", layout="userdata at the end", chip=7634944, swapped=True)
    d.hash = TEN
    ctx = setup(d, {"type reinstall": "reinstall"})
    assert ctx.code == 0 and d.running() == "2026.12.1" and d.forbidden == [], ctx.ui.text


def ten(system, layout="userdata at the end", **more):
    d = Display(system, layout=layout, chip=7634944, swapped=True, **more)
    d.hash, d.screen = TEN, "1200x1920"
    return d


def refused(d, ctx):
    assert ctx.code == 1 and "Nothing was changed" in ctx.ui.text, ctx.ui.text
    assert set(d.parts.values()) <= {"stock", "first"} and not d.erased and d.forbidden == []


@pytest.mark.parametrize("slot", "ab")
@pytest.mark.parametrize("more", [{}, {"Type repartition": "repartition"}])
def test_the_10_inch_display_goes_on_from_the_first_projects_system(setup, more, slot):
    d = ten("first", slot=slot)
    ctx = setup(d, more)
    assert ctx.code == 0 and d.running() == "2026.12.1" and d.forbidden == [], ctx.ui.text
    assert d.size(f"system_{slot}") == (768 if more else 512) << 20
    assert "one owner has done this" in ctx.ui.text


def test_the_10_inch_display_with_the_first_system_can_begin_in_fastboot(setup):
    d = ten("first")
    d.mode = Mode.FASTBOOT
    ctx = setup(d)
    assert ctx.code == 0 and d.running() == "2026.12.1" and d.forbidden == [], ctx.ui.text


def test_a_rerun_on_the_10_inch_display_still_knows_it(setup):
    """The model is asked again in fastboot, when the first system and its screen size are gone."""
    d = ten("first")
    d.never_starts = {"a"}
    assert setup(d).code == 1
    d.never_starts = set()
    ctx = setup(d)
    assert ctx.code == 0 and d.running() == "2026.12.1" and d.forbidden == [], ctx.ui.text


@pytest.mark.parametrize("hash, screen", [(TEN, "800x1280"), ("802e273eca8ccaaa69b1623f96cd7e11", "1200x1920")])
def test_a_screen_that_does_not_fit_the_model_is_refused(setup, hash, screen):
    """The M10 for Japan is a 10-inch board with the 8-inch screen. Nobody has tried it."""
    d = ten("first")
    d.hash, d.screen = hash, screen
    refused(d, setup(d))


def test_a_screen_of_another_size_is_refused(setup):
    d = ten("first")
    d.screen = "1024x600"
    refused(d, setup(d))


LABEL = {"Type X701": "X701"}


@pytest.mark.parametrize("slot", "ab")
@pytest.mark.parametrize("more", [{}, {"Type repartition": "repartition"}, {"type skip": "skip"}])
def test_the_10_inch_display_goes_on_from_lenovos_system(setup, more, slot):
    d = ten("stock", slot=slot)
    ctx = setup(d, {**LABEL, **more})
    assert ctx.code == 0 and d.running() == "2026.12.1" and d.forbidden == [], ctx.ui.text
    assert d.size(f"system_{slot}") == (768 if "Type repartition" in more else 512) << 20
    assert "nobody has used this tool yet" in ctx.ui.text
    assert (ctx.paths.backup / "SHA256SUMS").is_file() == ("type skip" not in more)
    assert sum("Type X701" in q for q in ctx.ui.asked) == 1


def test_the_label_is_asked_before_anything_is_changed(setup):
    """Lenovo's system does not tell the screen's size, and the M10 for Japan may have the same ID."""
    d = ten("stock")
    ctx = setup(d)
    refused(d, ctx)
    assert "SD-X701" in ctx.ui.text and d.locked and not any("Type install" in q for q in ctx.ui.asked)


def test_a_rerun_from_lenovos_system_does_not_ask_the_label_again(setup):
    d = ten("stock")
    d.never_starts = {"a"}
    assert setup(d, LABEL).code == 1
    d.never_starts = set()
    ctx = setup(d)
    assert ctx.code == 0 and d.running() == "2026.12.1" and not any("Type X701" in q for q in ctx.ui.asked), ctx.ui.text


def test_an_unlocked_10_inch_display_that_does_not_start_can_be_installed(setup):
    d = ten("stock")
    d.locked, d.mode = False, Mode.FASTBOOT
    refused(d, setup(d, folder="one"))
    d.mode = Mode.FASTBOOT
    ctx = setup(d, LABEL, folder="two")
    assert ctx.code == 0 and d.running() == "2026.12.1" and d.forbidden == [], ctx.ui.text


def test_the_8_inch_display_is_not_asked_about_the_10_inch_label(setup):
    ctx = setup(Display("stock"))
    assert ctx.code == 0 and "X701" not in ctx.ui.text


def test_other_commands_do_not_ask_the_label(setup):
    ctx = setup(ten("stock"), command="wifi")
    assert ctx.code == 1 and "Nothing was changed" in ctx.ui.text and not ctx.ui.asked


LONGER = "userdata to the last sector"


def test_another_10_inch_display_has_a_little_more_user_storage(setup):
    """Its fastboot says 0x434bde00 bytes, 7 sectors more than the first one. All other sizes are the same."""
    d = ten("lineage", LONGER)
    assert d.size("userdata") == 0x434bde00
    before = {p.name: (p.first, p.last) for p in d.slots()}
    ctx = setup(d, GO, command="repartition")
    assert ctx.code == 0 and d.forbidden == [] and d.data == "the owner's", ctx.ui.text
    now = {p.name: (p.first, p.last) for p in d.slots()}
    assert now["userdata"] == (3152368, 7405534) and d.size("system_a") == 768 << 20
    ours = {f"{p}_{s}" for p in ("system", "vendor", "oem", "vbmeta") for s in "ab"} | {"userdata"}
    assert {n for n in now if now[n] != before[n]} == ours


@pytest.mark.parametrize("system, more", [("first", {}), ("stock", LABEL)])
def test_that_one_can_be_repartitioned_in_the_installation_too(setup, system, more):
    d = ten(system, LONGER)
    ctx = setup(d, {**more, **GO})
    assert ctx.code == 0 and d.forbidden == [] and d.size("system_a") == 768 << 20, ctx.ui.text


def test_a_display_that_an_older_version_refused_can_be_repartitioned_later(setup, monkeypatch):
    from lenlin import table
    d = ten("first", LONGER)
    with monkeypatch.context() as older:
        older.delitem(table.LAYOUTS, LONGER)
        older.setattr(table, "_layouts", lambda now: list(table.LAYOUTS.values()))
        ctx = setup(d, GO)
        assert ctx.code == 0 and "not in a layout this tool knows" in ctx.ui.text
    assert d.size("system_a") == 512 << 20
    d.data = "the owner's"
    ctx = setup(d, GO, command="repartition")
    assert ctx.code == 0 and d.size("system_a") == 768 << 20 and d.data == "the owner's", ctx.ui.text
