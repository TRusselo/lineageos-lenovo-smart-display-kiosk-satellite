#!/usr/bin/env python3
"""The image checks find what would keep a Lenovo Smart Display from starting."""
import hashlib
import importlib
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
check = importlib.import_module("check-amber-image")

CMDLINE = ("console=ttyMSM0,115200,n8 androidboot.hardware=msm8x53 androidboot.boot_devices=soc/7824900.sdhci "
           "firmware_class.path=/vendor/firmware androidboot.selinux=permissive")


def boot(kernel=b"K" * 5000, ramdisk=98, address=0x10008000, cmdline=CMDLINE, version=0):
    head = struct.pack("<8s10I", b"ANDROID!", len(kernel), address, ramdisk, 0x11000000, 0, 0x10F00000,
                       0x10000100, 2048, version, 0)
    head += b"\0" * 16 + cmdline.encode().ljust(512, b"\0")
    return head.ljust(2048, b"\0") + kernel


def vbmeta(flags=1, minor=0, parts=("boot", "system", "vendor", "product"), root=True):
    descriptors = b""
    for part in parts:
        name = part.encode()
        if part == "boot":
            body = struct.pack(">Q32sIIII60x", 0, b"sha256", len(name), 0, 0, 0) + name
            tag = 2
        else:
            body = struct.pack(">IQQQIIIQQ32sIIII60x", 1, 0, 0, 0, 0, 0, 0, 0, 0, b"sha1", len(name), 0, 0, 0) + name
            tag = 1
        body += b"\0" * (-len(body) % 8)
        descriptors += struct.pack(">QQ", tag, len(body)) + body
    if root:
        line = b"root=PARTUUID=$(ANDROID_SYSTEM_PARTUUID)"
        body = struct.pack(">II", 2, len(line)) + line
        body += b"\0" * (-len(body) % 8)
        descriptors += struct.pack(">QQ", 3, len(body)) + body
    head = struct.pack(">4sII", b"AVB0", 1, minor) + struct.pack(">QQ", 0, len(descriptors))
    head += struct.pack(">I10Q", 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, len(descriptors))
    head += struct.pack(">QI", 0, flags)
    return head.ljust(256, b"\0") + descriptors


class Battery(unittest.TestCase):
    """The charger chip's driver makes up a battery at 50 percent. Android must not hear of it."""
    OURS = "VENDOR/lib/hw/android.hardware.health@2.0-impl-2.1-amber.so"
    STOCK = "VENDOR/lib/hw/android.hardware.health@2.0-impl-2.1.so"

    def test_the_health_service_leaves_the_battery_out(self):
        device = Path(__file__).resolve().parent.parent / "sources/device/lenovo/amber"
        self.assertIn('ignorePowerSupplyNames.push_back(android::String8("battery"))',
                      (device / "health/impl.cpp").read_text())
        rules = (device / "device.mk").read_text()
        self.assertIn("android.hardware.health@2.1-impl-amber ", rules)
        self.assertNotIn("android.hardware.health@2.1-impl ", rules)

    def test_it_still_counts_as_plugged_in(self):
        # Android calls a device without a battery "not charging": it may doze, and at 0 percent it holds back
        # the jobs that wait for a charger.
        device = Path(__file__).resolve().parent.parent / "sources/device/lenovo/amber"
        self.assertIn("batteryLevel = 100;", (device / "health/impl.cpp").read_text())
        self.assertIn('<bool name="config_enableAutoPowerModes">false</bool>',
                      (device / "overlay/frameworks/base/core/res/res/values/config.xml").read_text())

    def test_the_status_bar_survives_the_battery_going_away(self):
        # System UI asks for the time left in the background. When it hears that there is no battery before the
        # answer comes, it has removed the text the answer is for, and it crashed over and over on a 10-inch.
        base = Path(__file__).resolve().parent.parent / "patches/amber/frameworks/base"
        patch = "".join(p.read_text() for p in base.glob("*.patch"))
        self.assertRegex(patch, r"getEstimatedTimeRemainingString\(\(String estimate\) -> \{\n"
                                r"(\+ .*//.*\n)*\+ +if \(mBatteryPercentView == null\) \{\n\+ +return;\n\+ +\}\n")

    def test_our_overlay_goes_before_lineages(self):
        # LineageOS turns Doze on in a product overlay, and those win over every device overlay. Of the product
        # overlays the first wins, so ours has to be one, from a makefile inherited before LineageOS's.
        device = Path(__file__).resolve().parent.parent / "sources/device/lenovo/amber"
        rules = (device / "device.mk").read_text()
        self.assertRegex(rules, r"(?m)^PRODUCT_PACKAGE_OVERLAYS \+= \\\n    \$\(LOCAL_PATH\)/overlay$")
        self.assertNotIn("DEVICE_PACKAGE_OVERLAYS", rules)
        product = (device / "lineage_amber.mk").read_text()
        self.assertLess(product.index("device/lenovo/amber/device.mk"), product.index("vendor/lineage/config/"))

    def test_the_built_framework_has_doze_off(self):
        dump = "    resource 0x0111006e bool/config_enableAutoPowerModes\n      () {}\n    resource 0x0111006f bool/other\n      () true\n"
        self.assertEqual(check.doze_problems(dump.format("false")), [])
        self.assertEqual(len(check.doze_problems(dump.format("true"))), 1)
        self.assertEqual(len(check.doze_problems("")), 1)

    def test_the_image_has_only_our_library(self):
        # The service takes the first library it finds, so Android's own must not be there too.
        self.assertTrue(any(re.match(p, self.OURS) for p in check.MUST_HAVE))
        self.assertTrue(any(re.match(p, self.STOCK) for p in check.MUST_NOT_HAVE))
        self.assertFalse(any(re.match(p, self.OURS) for p in check.MUST_NOT_HAVE))


class Backlight(unittest.TestCase):
    """Android's own lowest brightness, 10 of 255, is too bright for a bedroom, and nothing could turn the backlight off."""
    ROOT = Path(__file__).resolve().parent.parent
    BASE = ROOT / "patches/amber/frameworks/base"

    def added(self, name):
        text = (self.BASE / name).read_text()
        return "\n".join(line[1:] for line in text.splitlines() if line.startswith("+") and not line.startswith("+++"))

    def test_brightness_goes_down_to_1(self):
        # Not 0: Android 11 would then map every other level wrong.
        overlay = self.ROOT / "sources/device/lenovo/amber/overlay/frameworks/base/core/res/res/values/config.xml"
        self.assertIn('<integer name="config_screenBrightnessSettingMinimum">1</integer>', overlay.read_text())

    def test_the_lowest_level_turns_the_backlight_off(self):
        added = self.added("0003-LocalDisplayAdapter-Turn-the-backlight-off-at-the-lowest-brightness.patch")
        self.assertIn("if (brightness == PowerManager.BRIGHTNESS_MIN)", added)
        self.assertIn("brightness = PowerManager.BRIGHTNESS_OFF_FLOAT;", added)

    def test_androids_slider_stops_above_off(self):
        added = self.added("0004-BrightnessController-Keep-the-slider-above-off.patch")
        self.assertIn("LOWEST_LIT_BACKLIGHT = 1f / 254", added)
        self.assertIn("mMinimumBacklight = Math.max(LOWEST_LIT_BACKLIGHT,", added)
        self.assertIn("Math.max(brightnessValue, min)", added)

    def test_the_built_framework_is_checked_for_it(self):
        dump = "    resource 0x010e00a1 integer/config_screenBrightnessSettingMinimum\n      () {}\n"
        self.assertEqual(check.brightness_problems(dump.format(1)), [])
        self.assertEqual(len(check.brightness_problems(dump.format(10))), 1)
        self.assertEqual(len(check.brightness_problems("")), 1)


class Touch(unittest.TestCase):
    def test_every_touchscreen_is_turned_with_the_panel(self):
        device = Path(__file__).resolve().parent.parent / "sources/device/lenovo/amber"
        rules = (device / "device.mk").read_text()
        for name in ("himax-touchscreen", "goodix-ts", "fts_ts", "Elan_Touchscreen"):
            with self.subTest(name):
                self.assertIn("touch.orientation = ORIENTATION_270", (device / f"configs/idc/{name}.idc").read_text())
                self.assertIn(f"/usr/idc/{name}.idc", rules)
                self.assertTrue(any(re.search(p, f"VENDOR/usr/idc/{name}.idc") for p in check.MUST_HAVE))


class Widevine(unittest.TestCase):
    root = Path(__file__).resolve().parent.parent

    def test_its_files_are_pinned_and_checked_in_the_image(self):
        listed = check.pinned()
        for name in ("lib/libwvhidl.so", "bin/hw/android.hardware.drm@1.3-service.widevine"):
            self.assertRegex(listed[name], "^[0-9a-f]{64}$")
        self.assertIn("lib/libOmxCore.so", listed)          # Lenovo's own are still among them
        self.assertNotIn("lib/liboemcrypto.so", listed)     # another chip's: the display uses the software level

    def test_the_source_cannot_change(self):
        text = (self.root / "blobs/amber/widevine.txt").read_text()
        self.assertRegex(text, r"(?m)^url https://\S+/[0-9a-f]{40}/")

    def test_android_can_start_and_find_it(self):
        device = self.root / "sources/device/lenovo/amber"
        rc = (device / "drm/amber_widevine.rc").read_text()
        self.assertIn("service vendor.drm-widevine-hal-1-3 /vendor/bin/hw/android.hardware.drm@1.3-service.widevine", rc)
        self.assertIn("mkdir /data/vendor/mediadrm 0770 media mediadrm", rc)
        manifest = (device / "manifest.xml").read_text()
        for name in ("ICryptoFactory", "IDrmFactory"):
            self.assertIn(f"<fqname>@1.3::{name}/widevine</fqname>", manifest)
        self.assertIn("libprotobuf-cpp-lite-3.9.1", (device / "device.mk").read_text())


class Boot(unittest.TestCase):
    def test_accepts_the_right_one(self):
        self.assertEqual(check.boot_problems(boot(), b"K" * 5000), [])

    def test_names_each_problem(self):
        for wrong, word in ((dict(kernel=b"X" * 5000), "kernel"), (dict(ramdisk=0), "ramdisk"),
                            (dict(address=0x80008000), "address"), (dict(version=2), "version"),
                            (dict(cmdline="quiet"), "command line")):
            with self.subTest(word):
                problems = check.boot_problems(boot(**wrong), b"K" * 5000)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(word, problems[0])


class Vbmeta(unittest.TestCase):
    def test_accepts_the_right_one(self):
        self.assertEqual(check.vbmeta_problems(vbmeta()), [])

    def test_names_each_problem(self):
        for wrong, word in ((dict(flags=0), "flags"), (dict(minor=1), "1.0"), (dict(root=False), "root"),
                            (dict(parts=("boot", "system", "vendor")), "product")):
            with self.subTest(word):
                problems = check.vbmeta_problems(vbmeta(**wrong))
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(word, problems[0])

    def test_boot_must_be_the_image_it_was_signed_with(self):
        """The bootloader starts no recovery from another one."""
        image = boot()
        name, salt = b"boot", b"salt"
        body = struct.pack(">Q32sIIII60x", len(image), b"sha256", len(name), len(salt), 32, 0) + name + salt
        body += hashlib.sha256(salt + image).digest()
        body += b"\0" * (-len(body) % 8)
        descriptor = struct.pack(">QQ", 2, len(body)) + body
        head = struct.pack(">4sII", b"AVB0", 1, 0) + struct.pack(">QQ", 0, len(descriptor))
        head += struct.pack(">I10Q", 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, len(descriptor)) + struct.pack(">QI", 0, 1)
        signed = head.ljust(256, b"\0") + descriptor
        self.assertEqual(check.match_problems(image + b"\0" * 4096, signed), [])
        self.assertEqual(len(check.match_problems(image[:-1] + b"X", signed)), 1)
        self.assertEqual(len(check.match_problems(image, vbmeta(parts=("system",)))), 1)

    def test_refuses_other_files(self):
        self.assertEqual(len(check.vbmeta_problems(b"nope" * 100)), 1)


class Recovery(unittest.TestCase):
    """TWRP is in the boot image: Android's factory reset restarts into it."""
    def pack(self, rotation=b"270", device=b"amber", touch=None):
        maker = importlib.import_module("make-amber-recovery")
        library = b"\0" * maker.TOUCH_AT + (touch or maker.TOUCH_AMBER)
        return maker.pack({"prop.default": (0o100644, b"ro.twrp.version=3\nro.product.device=" + device
                                            + b"\npersist.twrp.rotation=" + rotation + b"\n"),
                           "sbin/recovery": (0o100755, b"\x7fELF"), "sbin/libminuitwrp.so": (0o100755, library)})

    def test_accepts_the_right_one(self):
        self.assertEqual(check.recovery_problems(self.pack()), [])

    def test_names_each_problem(self):
        for ramdisk, word in ((b"", "no recovery"), (b"\x1f\x8bnope", "no recovery"), (self.pack(rotation=b"90"), "upside down"),
                              (self.pack(device=b"crown"), "crown"), (self.pack(touch=b"\1" * 14), "touch")):
            with self.subTest(word):
                problems = check.recovery_problems(ramdisk)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(word, problems[0])


class Speaker(unittest.TestCase):
    """Every standby stops the speaker's clock, and the next sound fades in: the first word is lost."""
    ROOT = Path(__file__).resolve().parent.parent

    def test_the_speaker_stays_out_of_standby(self):
        props = (self.ROOT / "sources/device/lenovo/amber/system.prop").read_text().splitlines()
        self.assertEqual([p for p in props if p.startswith("ro.audio.flinger_standbytime_ms=")],
                         ["ro.audio.flinger_standbytime_ms=4294967295"])

    def test_bluetooth_outputs_still_go_idle(self):
        name = "frameworks/av/0003-AudioFlinger-Let-Bluetooth-outputs-idle-after-the-usual-delay.patch"
        ours = self.ROOT / "patches/amber" / name
        self.assertTrue(ours.is_file(), "the Bluetooth patch is missing")
        self.assertEqual(ours.read_bytes(), (self.ROOT / "patches/biscuit" / name).read_bytes())

    def test_the_built_image_is_checked_for_it(self):
        self.assertIn('("ro.audio.flinger_standbytime_ms", "4294967295")',
                      (self.ROOT / "scripts/check-amber-image.py").read_text())


class Adapters(unittest.TestCase):
    def test_reads_several(self):
        board = "TARGET_LD_SHIM_LIBS := /vendor/lib/a.so|x.so\nTARGET_LD_SHIM_LIBS += /vendor/lib/hw/b@1.0-impl.so|y.so\n"
        self.assertEqual(check.adapters(board), {"VENDOR/lib/a.so": ["x.so"], "VENDOR/lib/hw/b@1.0-impl.so": ["y.so"]})


class Codecs(unittest.TestCase):
    """Android gives up on every codec when the service dies on one the list names."""
    ROOT = Path(__file__).resolve().parent.parent

    def test_the_list_has_the_hardware_decoders(self):
        import xml.etree.ElementTree as tree
        codecs = tree.parse(self.ROOT / "sources/device/lenovo/amber/configs/media/media_codecs.xml").getroot()
        names = {codec.get("name").rsplit(".", 1)[-1] for codec in codecs.iter("MediaCodec")}
        self.assertEqual(names, {"avc", "hevc", "vp8", "vp9", "mpeg2", "mpeg4", "h263"})

    def test_the_decoder_may_use_the_calls_it_needs(self):
        policy = (self.ROOT / "sources/device/lenovo/amber/configs/media/mediacodec.policy").read_text()
        for call in ("eventfd2", "pselect6"):
            self.assertRegex(policy, rf"(?m)^{call}: 1$")


class Libraries(unittest.TestCase):
    """Lenovo's libraries find every function they need in this image."""
    LIBS = {"SYSTEM/lib/libsparse.so": ([], set(), {"_Z12sparse_crc32jPKvj"}),
            "SYSTEM/lib/libc.so": ([], set(), {"read"}),
            "VENDOR/lib/librecovery_updater_msm.so": (["libsparse.so", "libc.so"], {"sparse_crc32", "read"}, set()),
            "VENDOR/lib/libsparse_shim.so": ([], set(), {"sparse_crc32"})}

    def test_names_a_function_nothing_offers(self):
        problems = check.library_problems(["VENDOR/lib/librecovery_updater_msm.so"], self.LIBS, {})
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("sparse_crc32", problems[0])

    def test_counts_the_adapter(self):
        shims = {"VENDOR/lib/librecovery_updater_msm.so": ["libsparse_shim.so"]}
        self.assertEqual(check.library_problems(["VENDOR/lib/librecovery_updater_msm.so"], self.LIBS, shims), [])

    def test_names_a_missing_library(self):
        libs = {"VENDOR/lib/a.so": (["libgone.so"], set(), set())}
        self.assertIn("libgone.so", check.library_problems(["VENDOR/lib/a.so"], libs, {})[0])

    def test_reads_a_real_library(self):
        with tempfile.TemporaryDirectory() as folder:
            source, library = Path(folder) / "a.c", Path(folder) / "a.so"
            source.write_text("extern int wanted(void); int offered(void) { return wanted(); }")
            subprocess.run(["cc", "-shared", "-fPIC", "-nostdlib", "-o", library, source], check=True)
            _, wants, offers = check.library(library.read_bytes())
        self.assertIn("wanted", wants)
        self.assertIn("offered", offers)


class Size(unittest.TestCase):
    def test_sparse_images_count_unpacked(self):
        sparse = struct.pack("<IHHHHIIII", 0xED26FF3A, 1, 0, 28, 12, 4096, 1000, 3, 0)
        self.assertEqual(check.image_size(sparse, 500), 4096000)
        self.assertEqual(check.image_size(b"\0" * 64, 500), 500)


class Script(unittest.TestCase):
    def test_check_image_needs_no_update_zip(self):
        root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "tree"
            files = tree / "out/target/product/amber/obj/PACKAGING/target_files_intermediates"
            files.mkdir(parents=True)
            with zipfile.ZipFile(files / "lineage_amber-target_files-1.zip", "w") as target:
                target.writestr("SYSTEM/build.prop", "")
            done = subprocess.run([root / "scripts/check-image.sh"], capture_output=True, text=True,
                                  env={**os.environ, "DEVICE": "amber", "LINEAGE_TREE": str(tree),
                                       "ECHO_WORKSPACE": tmp})
        self.assertIn("missing IMAGES/boot.img", done.stdout, done.stderr)


if __name__ == "__main__":
    unittest.main()
