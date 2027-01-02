"""Whole runs, on a pretend display with a pretend person."""
import pytest

from lenlin.modes import Mode
from tests.display import Display

NEW = "2026.12.1"


def finished(ctx, display, slot="a"):
    assert ctx.code == 0, ctx.ui.text
    assert display.forbidden == []
    assert display.active == slot and display.running() == NEW and display.mode == Mode.ADB
    assert display.wifi == "HomeNet"
    assert not ctx.paths.progress.exists()


def writes(ctx):
    keep = ("flash", "erase", "set_active", "at_auth")
    return [" ".join(c.split()[3:5]) for c in ctx.runner.log if c.startswith("fastboot -s") and c.split()[3] in keep]


@pytest.mark.parametrize("slot", "ab")
@pytest.mark.parametrize("start", ["stock", "first"])
def test_from_either_start_on_either_slot(setup, start, slot):
    d = Display(start, slot=slot)
    ctx = setup(d)
    finished(ctx, d, slot)
    assert d.kiosk and d.owner
    assert writes(ctx) == [f"flash {p}_{slot}" for p in ("system", "vendor", "oem", "boot", "vbmeta")] + [
        "erase userdata", f"set_active {slot}"]


def test_stock_is_copied_first_and_can_be_skipped(setup):
    d = Display("stock")
    ctx = setup(d)
    copy = ctx.paths.backup / "partitions"
    assert (copy / "persist.bin").is_file() and not (copy / "userdata.bin").exists()
    assert (ctx.paths.backup / "SHA256SUMS").is_file()
    d = Display("stock")
    ctx = setup(d, {"make the copy": "skip"}, folder="two")
    finished(ctx, d)
    assert not ctx.paths.backup.exists() and not any("EDL mode**" in b for b in ctx.ui.boxes)


def test_first_firmware_needs_no_buttons(setup):
    ctx = setup(Display("first"))
    assert not any("VOLUME" in b for b in ctx.ui.boxes if not b.startswith("Plug the display's USB"))


def test_settings_go_through_the_web_page(setup):
    d = Display("first")
    ctx = setup(d)
    lines = ctx.ui.lines
    export = next(i for i, l in enumerate(lines) if "http://192.0.2.7:2324" in l and "export" in l)
    assert export < next(i for i, l in enumerate(lines) if "Erasing the old data" in l)
    assert "Import your exported settings" in "\n".join(lines[export + 1:])


def test_all_questions_come_before_the_first_download(setup, online):
    d = Display("first")
    ctx = setup(d)
    lines = ctx.ui.lines
    last = max(i for i, l in enumerate(lines) if l.startswith("[ask]") and ("Wi-Fi" in l or "repartition" in l))
    assert last < next(i for i, l in enumerate(lines) if "Download LineageOS" in l)


def test_a_tablet(setup):
    d = Display("first")
    ctx = setup(d, {"F-Droid": "yes"}, argv=["--no-kiosk"])
    finished(ctx, d)
    assert not d.kiosk and d.props["persist.echo.ks_install"] == "0"
    log = ctx.runner.log
    off = next(i for i, c in enumerate(log) if "setprop persist.echo.ks_install 0" in c)
    assert off < next(i for i, c in enumerate(log) if "wifi connect" in c)
    assert any("max_cached_processes 12" in c for c in log) and any(" install -r" in c for c in log)
    assert "Kiosk Satellite's settings" not in " ".join(ctx.ui.titles)


@pytest.mark.parametrize("args", [[], ["--no-kiosk"]])
def test_the_app_store_is_offered_to_kiosks_and_tablets(setup, args):
    ctx = setup(Display("first"), argv=args)
    assert ctx.code == 0 and "F-Droid" in " ".join(ctx.ui.asked)
    assert not any(" install -r" in c for c in ctx.runner.log)
    d = Display("first")
    ctx = setup(d, {"F-Droid": "yes"}, argv=args, folder="two")
    finished(ctx, d)
    assert sum(" install -r" in c for c in ctx.runner.log) == 1 and d.kiosk == (not args)


def test_lineage_can_be_kept(setup):
    d = Display("lineage")
    ctx = setup(d)
    assert ctx.code == 0 and not d.erased and writes(ctx) == []


def test_lineage_can_be_reinstalled(setup):
    d = Display("lineage")
    ctx = setup(d, {"type reinstall": "reinstall"})
    finished(ctx, d)
    assert d.erased


def test_a_kiosk_becomes_a_tablet_only_by_erasing(setup):
    d = Display("lineage")
    ctx = setup(d, argv=["--no-kiosk"])
    assert ctx.code == 1 and not d.erased and "Nothing was changed" in ctx.ui.text
    d = Display("lineage")
    finished(setup(d, {"Type reinstall": "reinstall"}, argv=["--no-kiosk"], folder="two"), d)
    assert not d.kiosk


def test_a_tablet_becomes_a_kiosk_without_erasing(setup):
    d = Display("lineage")
    d.kiosk = d.owner = False
    d.props["persist.echo.ks_install"] = "0"
    ctx = setup(d, argv=["--kiosk"])
    assert ctx.code == 0 and d.owner and not d.erased


def test_a_tablet_stays_one(setup):
    d = Display("lineage")
    d.kiosk = d.owner = False
    d.props["persist.echo.ks_install"] = "0"
    ctx = setup(d)
    assert ctx.code == 0 and not d.kiosk


def test_an_account_on_the_display_is_explained(setup):
    d = Display("lineage")
    d.kiosk = d.owner = False
    d.props["persist.echo.ks_install"], d.accounts = "0", True
    ctx = setup(d, argv=["--kiosk"])
    assert ctx.code == 0 and "account" in ctx.ui.text


def test_wrong_password_asks_again_and_shows_nothing(setup):
    d = Display("first")
    ctx = setup(d, {"Password (": "wrongpass", "Type the password again": "hunter22"})
    finished(ctx, d)
    assert "hunter22" not in "\n".join(ctx.runner.log) and "wrongpass" not in "\n".join(ctx.runner.log)


def test_wifi_on_the_screen(setup):
    d = Display("first")
    ctx = setup(d, {"Wi-Fi name": ""})
    finished(ctx, d)
    assert any("Choose your Wi-Fi" in b for b in ctx.ui.boxes)


def test_ten_inch_and_other_devices_are_refused(setup):
    d = Display("stock")
    d.hash = "0" * 32
    ctx = setup(d)
    assert ctx.code == 1 and "10-inch" in ctx.ui.text and "lenovo-display-ha-kiosk" in ctx.ui.text and writes(ctx) == []


TEN_INCH = "d297f657599cca07f365a13dfa8d3ec6"


def test_the_ten_inch_in_fastboot_is_started_to_see_what_it_runs(setup):
    d = Display("lineage", layout="userdata at the end", chip=7634944, swapped=True)
    d.hash = TEN_INCH
    d.locked, d.mode = False, Mode.FASTBOOT
    finished(setup(d, {"Type repartition": "repartition"}, command="repartition"), d)


def test_more_space_on_the_ten_inch(setup):
    """Its bootloader swaps the IDs of the two slots in the first copy of the table only."""
    from lenlin import table
    d = Display("lineage", layout="userdata at the end", chip=7634944, swapped=True)
    d.hash = TEN_INCH
    ctx = setup(d, {"Type repartition": "repartition"}, command="repartition")
    finished(ctx, d)
    assert table.is_done(*d.table) == "a" and d.size("system_a") == 768 << 20


def test_a_display_without_a_hardware_id_is_asked_about(setup):
    d = Display("stock")
    d.hash = ""
    assert setup(d).code == 1
    d = Display("stock")
    d.hash = ""
    finished(setup(d, {"Type 8501": "8501"}, folder="two"), d)


def test_the_2018_bootloader_needs_force_and_the_word(setup):
    d = Display("stock")
    d.bootloader = "2018"
    ctx = setup(d)
    assert ctx.code == 1 and "--force" in ctx.ui.text and writes(ctx) == [] and d.locked
    assert setup(d, argv=["--force"], folder="two").code == 1 and d.locked
    finished(setup(d, {"Type force": "force"}, argv=["--force"], folder="three"), d)


def test_a_2018_bootloader_that_says_it_is_locked_asks_where_it_can_be_seen(setup):
    """Issue 13: the question came under the spinner, and looked like a hang."""
    d = Display("stock")
    d.bootloader = "2018, says locked"
    answers = {"Type 8501": "8501"}
    ctx = setup(d, answers)
    assert ctx.code == 1 and "--force" in ctx.ui.text and writes(ctx) == [] and d.locked
    ctx = setup(d, {**answers, "Type force": "force"}, argv=["--force"], folder="two")
    finished(ctx, d)
    assert sum("Type force" in a for a in ctx.ui.asked) == 1


def test_force_lifts_nothing_else(setup):
    d = Display("stock")
    d.hash, d.bootloader = "0" * 32, "2018"
    ctx = setup(d, {"Type force": "force"}, argv=["--force"])
    assert ctx.code == 1 and writes(ctx) == []


def test_a_start_that_fails_is_installed_again_once(setup):
    d = Display("first")
    d.never_starts = {"a"}
    real, seen = d.start, []

    def start(gap=3.0):
        seen.append(d.active)
        if len(seen) > 1:
            d.never_starts = set()
        real(gap)
    d.start = start
    finished(setup(d), d)


def test_a_slot_that_never_starts_offers_the_other_one(setup):
    d = Display("stock")
    d.never_starts = {"a"}
    ctx = setup(d, {"Type old": "old"})
    assert ctx.code == 1 and d.active == "b" and d.forbidden == [] and "other system" in ctx.ui.text


def test_a_slot_that_never_starts_ends_in_a_report(setup):
    d = Display("first")
    d.never_starts = {"a"}
    ctx = setup(d)
    assert ctx.code == 1 and list(ctx.paths.root.glob("report-*.zip")) and "/issues/new" in ctx.ui.text
    assert d.fastboot_reachable


def test_a_rerun_after_falling_back_keeps_the_slot(setup):
    d = Display("first", slot="b")
    d.never_starts = {"b"}
    assert setup(d).code == 1
    d.never_starts, d.active = set(), "a"
    d.buttons(Mode.FASTBOOT)
    finished(setup(d), d, "b")


def test_a_rerun_asks_nothing_twice(setup):
    d = Display("first")
    d.never_starts = {"a"}
    setup(d)
    d.never_starts = set()
    ctx = setup(d)
    finished(ctx, d)
    assert not any("repartition" in q or "Wi-Fi name" in q for q in ctx.ui.asked)


def test_the_numbers_never_change_in_a_run(setup):
    ctx = setup(Display("stock"), {"Type repartition": "repartition"})
    totals = {l.split("/")[1].split("]")[0] for l in ctx.ui.lines if l.startswith("[") and "/" in l.split("]")[0]}
    assert len(totals) == 1


@pytest.mark.parametrize("slot", "ab")
@pytest.mark.parametrize("layout", ["userdata in the middle", "userdata at the end", "userdata to the last sector"])
def test_repartitioning(setup, slot, layout):
    from lenlin import table
    d = Display("first", slot=slot, layout=layout)
    ctx = setup(d, {"Type repartition": "repartition"})
    finished(ctx, d, slot)
    assert table.is_done(*d.table) == slot and d.size(f"system_{slot}") == 768 << 20
    assert len(writes(ctx)) == 14


def test_repartitioning_a_chip_bigger_than_its_table(setup):
    """The kitchen display: the second copy is where the first one says, not at the end of the chip."""
    from lenlin import table
    d = Display("stock", layout="userdata at the end", chip=7634944)
    tail = d.tail
    ctx = setup(d, {"Type repartition": "repartition"})
    finished(ctx, d)
    assert table.is_done(*d.table) == "a" and d.tail == tail and len(writes(ctx)) == 14


@pytest.mark.parametrize("slot", "ab")
@pytest.mark.parametrize("command", ["setup", "repartition"])
def test_repartitioning_a_table_made_for_a_bigger_chip(setup, slot, command):
    """Issue 7: all partitions as on the kitchen display, but user storage goes on to the end of the chip."""
    from lenlin import table
    d = Display("first" if command == "setup" else "lineage", slot=slot, layout="userdata at the end", chip=7634944, whole=True)
    assert d.size("userdata") == 2434543 * 512
    before = {p.name: (p.first, p.last) for p in d.slots()}
    ctx = setup(d, {"Type repartition": "repartition"}, command=command)
    assert ctx.code == 0 and d.forbidden == [], ctx.ui.text
    now = {p.name: (p.first, p.last) for p in d.slots()}
    assert table.is_done(*d.table) == slot and d.size(f"system_{slot}") == 768 << 20
    assert now["userdata"] == (3152368, 7634910)
    ours = {f"{p}_{s}" for p in ("system", "vendor", "oem", "vbmeta") for s in "ab"} | {"userdata"}
    assert {n for n in now if now[n] != before[n]} == ours


@pytest.mark.parametrize("change", ["shorter", "moved", "in the middle"])
def test_only_a_longer_user_storage_is_a_known_layout(change):
    from lenlin import table
    from tests.gpt import CHIP, make
    old = list(table.LAYOUTS["userdata at the end"].old)
    if change == "shorter":
        old[-1] = ("userdata", 5200368, 7405526)
    elif change == "moved":
        old[-1] = ("userdata", 5200376, CHIP - 34)
    else:
        old[0] = ("persist", 40, 16415)
    with pytest.raises(table.Refused, match="not in a layout this tool knows"):
        table.new_table(*make(old, disk=CHIP), "a")
    with pytest.raises(table.Refused, match="not in a layout this tool knows"):
        table.old_table(*make(old, disk=CHIP))


def test_more_space_on_a_display_that_runs(setup):
    """lenlin repartition, on the kitchen display's chip."""
    from lenlin import table
    d = Display("lineage", layout="userdata at the end", chip=7634944)
    ctx = setup(d, {"Type repartition": "repartition", "type erase": "erase"}, command="repartition")
    finished(ctx, d)
    assert table.is_done(*d.table) == "a" and d.kiosk and d.owner
    for question in ("Wi-Fi name", "Fixed address", "F-Droid"):        # all of it is erased too
        assert any(question in q for q in ctx.ui.asked), question


@pytest.mark.parametrize("copy", [0, 1])
def test_power_cut_while_the_table_is_written(setup, copy):
    """Between the two copies the display still starts, with one new copy or a damaged one."""
    from lenlin import table
    answers = {"Type repartition": "repartition"}
    big = {"layout": "userdata at the end", "chip": 7634944}
    log = setup(Display("lineage", **big), answers, command="repartition", folder="count").runner.log
    counted = [c for c in log if c.split()[1:2] not in (["devices"], ["kill-server"])]
    at = [i for i, c in enumerate(counted, 1) if "of=/dev/block/mmcblk0" in c][copy]
    d = Display("lineage", **big)
    ctx = setup(d, answers, "power_cut", at, command="repartition", folder="cut")
    if ctx.code:
        d.plugged = True
        ctx = setup(d, answers, command="repartition", folder="cut")
    finished(ctx, d)
    assert table.is_done(*d.table) == "a", ctx.ui.text


def test_partitions_that_stay_are_not_ticked_off(setup):
    from lenlin import table
    from tests.gpt import make
    d = Display("first")
    d.table = list(make([(n, f, l + 8 if n == "limits" else l)
                         for n, f, l in table.LAYOUTS["userdata in the middle"].old]))
    ctx = setup(d, {"Type repartition": "repartition"})
    finished(ctx, d)
    for title in ("Give LineageOS the other system's space", "Install LineageOS in the new space",
                  "Start LineageOS from the new space"):
        assert f"Skipped: {title}." in ctx.ui.text and title not in ctx.ui.finished
    assert "Already done" not in ctx.ui.text
    after = ctx.ui.text[ctx.ui.text.index("Good to know"):]
    assert "The partitions were not changed" in after and "not in a layout this tool knows" in after


def test_repartitioning_a_done_display_installs_once(setup):
    from lenlin import table
    d = Display("lineage", slot="b")
    d.table = list(table.new_table(*d.table, "b"))
    ctx = setup(d, {"type reinstall": "reinstall", "Type repartition": "repartition"})
    finished(ctx, d, "b")
    assert len(writes(ctx)) == 7


def test_a_small_slot_is_never_chosen(setup):
    from lenlin import table
    d = Display("lineage", slot="b")
    d.table = list(table.new_table(*d.table, "b"))
    d.active = "a"
    d.buttons(Mode.FASTBOOT)
    ctx = setup(d, {"Type force": "force"})
    assert d.forbidden == [] and all("_a" not in w for w in writes(ctx) if w.startswith("flash"))


def test_unknown_partitions_are_left_alone(setup):
    from tests.gpt import make
    from lenlin import table
    d = Display("first")
    layout = [(n, f, l + 8 if n == "limits" else l) for n, f, l in table.LAYOUTS["userdata in the middle"].old]
    d.table = list(make(layout))
    before = list(d.table)
    ctx = setup(d, {"Type repartition": "repartition"})
    finished(ctx, d)
    assert d.table == before and len(writes(ctx)) == 7


def test_wake_word_files(setup, tmp_path):
    folder = tmp_path / "my files"
    (folder / "lib").mkdir(parents=True)
    (folder / "lib/libpryon.so").write_text("x")
    (folder / "models/one").mkdir(parents=True)
    (folder / "models/one/pryon.manifest").write_text("x")
    (folder / "locales.txt").write_text("en-US one")
    d = Display("first")
    ctx = setup(d, argv=["--wakeword", str(folder)])
    finished(ctx, d)
    assert "/data/pryon/models/one/pryon.manifest" in d.files and "/data/pryon/locales.txt" in d.files
    ctx = setup(Display("first"), argv=["--wakeword", str(tmp_path / "none")], folder="two")
    assert ctx.code == 0 and "not a folder" in ctx.ui.text


def test_no_internet_waits_for_the_person(setup, online):
    online.down = 2
    d = Display("first")
    ctx = setup(d)
    finished(ctx, d)
    assert "internet" in ctx.ui.text


@pytest.mark.parametrize("system, change, args", [
    ("stock", {}, []), ("first", {}, []), ("first", {}, ["--no-kiosk"]), ("lineage", {"mode": Mode.RECOVERY}, []),
    ("first", {"never_starts": {"a"}, "mode": Mode.FASTBOOT}, [])])
def test_nothing_is_erased_without_a_typed_word(setup, system, change, args):
    d = Display(system)
    vars(d).update(change)
    ctx = setup(d, {"Type install": ""}, argv=args)
    assert ctx.code == 1 and not d.erased and writes(ctx) == [] and "Nothing was changed" in ctx.ui.text


def test_a_kiosk_that_does_not_install_ends_in_words(setup):
    d = Display("first")
    d.no_store = True
    ctx = setup(d)
    assert ctx.code == 1 and d.starts >= 2 and "/issues/new" in ctx.ui.text


def test_a_fixed_address(setup):
    d = Display("first")
    ctx = setup(d, {"Fixed address": "192.0.2.50", "Gateway": "192.0.2.1"})
    finished(ctx, d)
    assert d.address == "192.0.2.50" and "http://192.0.2.50:2324" in ctx.ui.text


@pytest.mark.parametrize("updater, says", [(True, "Settings > System > Updater"), (False, "no update app yet")])
def test_a_tablet_is_told_how_it_gets_updates(setup, updater, says):
    d = Display("first")
    d.updater = updater
    assert says in setup(d, argv=["--no-kiosk"]).ui.text


def test_every_page_the_tool_names_exists():
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    pages = {n for f in (root / "installer/lenlin").glob("*.py")
             for n in re.findall(r'[^f] doc\("([^"]+)"(?:, "([^"]+)")?\)', f.read_text())}
    assert len(pages) >= 3
    for name, section in pages:
        text = (root / "docs/installer" / name).read_text()
        assert not section or re.search(rf"^#+ {section}$", text, re.M), (name, section)


def test_the_dark_screen_is_explained_before_the_first_part(setup):
    lines = setup(Display("first")).ui.lines
    note = next(i for i, l in enumerate(lines) if "screen stays off" in l)
    assert note < next(i for i, l in enumerate(lines) if "Installing part 1" in l)


def test_the_time_zone_is_named(setup):
    text = setup(Display("first")).ui.text
    assert "Setting the time zone to match this computer: America/Toronto." in text
    assert "change it later in LineageOS's settings" in text
