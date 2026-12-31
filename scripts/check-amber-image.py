#!/usr/bin/env python3
"""Check a built Lenovo Smart Display 8 image before anyone installs it.

usage: scripts/check-amber-image.py <target files zip> <vendor/lenovo/amber> <release>

It reads the target files the partition images come from: that the bootloader
will start it, that every image fits its partition, and that it has the
display's own parts and none of an Echo's.
"""
import gzip
import hashlib
import importlib
import re
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
recovery = importlib.import_module("make-amber-recovery")
SIZES = {"boot": 33554432, "system": 536870912, "vendor": 134217728, "product": 321912832, "vbmeta": 65536}
CMDLINE = ("androidboot.hardware=msm8x53", "firmware_class.path=/vendor/firmware",
           "androidboot.boot_devices=soc/7824900.sdhci")
MUST_HAVE = (
    # The layer of the Echo Shows
    r"SYSTEM/priv-app/EchoService/", r"SYSTEM/priv-app/KioskUpdater/", r"SYSTEM/bin/echo_service$", r"SYSTEM/bin/echo-ks-install$",
    r"SYSTEM/etc/init/init\.kiosk-satellite\.rc$", r"SYSTEM/etc/init/echo-stay-awake\.rc$",
    r"SYSTEM/etc/kiosk-satellite/rom\.json$",
    r"SYSTEM/bin/pryond$", r"VENDOR/overlay/EchoWifiOverlay\.apk$", r"PRODUCT/app/webview/",
    r"SYSTEM/system_ext/priv-app/SystemUI/", r"SYSTEM/media/bootanimation\.zip$",
    # What starts the display
    r"VENDOR/etc/fstab\.msm8x53$", r"VENDOR/etc/init/hw/init\.msm8x53\.rc$",
    r"VENDOR/etc/init/hw/init\.msm8x53\.usb\.rc$", r"VENDOR/ueventd\.rc$", r"VENDOR/etc/vintf/manifest\.xml$",
    r"VENDOR/lib/libsparse_shim\.so$", r"VENDOR/etc/media_codecs\.xml$", r"VENDOR/usr/idc/himax-touchscreen\.idc$",
    r"VENDOR/usr/idc/goodix-ts\.idc$",  # the 10" display's
    r"VENDOR/usr/idc/fts_ts\.idc$", r"VENDOR/usr/idc/Elan_Touchscreen\.idc$",  # other makers' touchscreens
    r"VENDOR/bin/amber_buttons$", r"VENDOR/etc/init/amber_buttons\.rc$",
    # Sensors and camera
    r"VENDOR/lib/hw/sensors\.amber\.so$", r"VENDOR/lib/hw/android\.hardware\.sensors@1\.0-impl\.so$",
    r"VENDOR/lib/hw/android\.hardware\.health@2\.0-impl-2\.1-amber\.so$",
    r"VENDOR/bin/hw/android\.hardware\.sensors@1\.0-service$",
    r"VENDOR/etc/permissions/android\.hardware\.sensor\.accelerometer\.xml$",
    r"VENDOR/bin/hw/android\.hardware\.camera\.provider@2\.4-service$",
    r"VENDOR/lib/hw/android\.hardware\.camera\.provider@2\.4-impl\.so$", r"VENDOR/etc/init/amber_camera\.rc$",
    r"VENDOR/etc/camera/camera_config\.xml$", r"SYSTEM/etc/camera$",
    r"VENDOR/etc/permissions/android\.hardware\.camera\.front\.xml$",
    # Bluetooth and video decoding
    r"VENDOR/lib/libbase_shim\.so$", r"(SYSTEM|VENDOR)/lib/hw/audio\.a2dp\.default\.so$",
    r"VENDOR/etc/a2dp_audio_policy_configuration\.xml$", r"VENDOR/etc/init/amber_bluetooth\.rc$",
    r"VENDOR/etc/permissions/android\.hardware\.bluetooth\.xml$",
    r"VENDOR/etc/permissions/android\.hardware\.bluetooth_le\.xml$",
    r"VENDOR/etc/seccomp_policy/mediacodec\.policy$",
    # Widevine
    r"VENDOR/etc/init/amber_widevine\.rc$", r"VENDOR/lib/libprotobuf-cpp-lite-3\.9\.1\.so$",
    r"SYSTEM/bin/bootctl$", r"VENDOR/bin/hw/android\.hardware\.boot@1\.0-service$",
    r"VENDOR/lib/hw/gralloc\.msm8953\.so$", r"VENDOR/lib/hw/hwcomposer\.msm8953\.so$",
    r"VENDOR/lib/hw/lights\.msm8953\.so$", r"VENDOR/lib/hw/audio\.primary\.amber\.so$",
    r"VENDOR/bin/hw/wpa_supplicant$", r"VENDOR/bin/hw/android\.hardware\.wifi@1\.0-service$",
    # Lenovo's partitions are mounted here
    r"ROOT/firmware/$", r"ROOT/dsp/$", r"ROOT/persist/$", r"ROOT/bt_firmware/$",
)
MUST_NOT_HAVE = (
    r"SYSTEM/priv-app/BiscuitService/", r"SYSTEM/bin/ks-install$", r"SYSTEM/etc/biscuit-ota/",
    r"(SYSTEM|VENDOR)/(.*/)?libamznaec_shim\.so$", r"SYSTEM/priv-app/LineageSetupWizard/",
    r".*/lib(pryon|pryonConfig|watermars|AFEMetadataDecoder|blu_native_toolkit)\.so$",
    r".*/com\.google\.android\.things\.sparrow",
    r"VENDOR/lib/hw/android\.hardware\.health@2\.0-impl-2\.1\.so$",  # reports the charger chip's made-up battery
)


def boot_problems(image: bytes, kernel: bytes) -> list:
    """What would keep the bootloader from starting this boot image."""
    if image[:8] != b"ANDROID!":
        return ["the boot image has no header"]
    size, address, ramdisk, _, _, _, tags, page, version, _ = struct.unpack_from("<10I", image, 8)
    cmdline = (image[64:576].rstrip(b"\0") + image[608:1632].rstrip(b"\0")).decode("ascii", "replace")
    problems = []
    if image[page:page + size] != kernel:
        problems.append("the boot image's kernel is not the pinned one")
    if not ramdisk:
        problems.append("the boot image has no ramdisk, and Lenovo's own always has one")
    if (address, tags) != (0x10008000, 0x10000100):
        problems.append(f"wrong load address: kernel {address:#x}, tags {tags:#x}")
    if version != 0:
        problems.append(f"the boot image has header version {version}, the bootloader knows 0")
    missing = [word for word in CMDLINE if word not in cmdline.split()]
    if missing:
        problems.append(f"the kernel command line has no {' '.join(missing)}")
    return problems


def recovery_problems(ramdisk: bytes) -> list:
    """What is wrong with the recovery, which Android's factory reset restarts into."""
    try:
        files = recovery.read_cpio(gzip.decompress(ramdisk))
        found = properties(files["prop.default"][1].decode())
        library = files[recovery.LIBRARY][1]
        files["sbin/recovery"]
    except (OSError, EOFError, ValueError, KeyError):
        return ["there is no recovery in the boot image"]
    problems = []
    if found.get("ro.product.device") != "amber":
        problems.append(f"the recovery is for {found.get('ro.product.device')}")
    if found.get("persist.twrp.rotation") != "270":
        problems.append("the recovery's picture would be upside down")
    if library[recovery.TOUCH_AT:recovery.TOUCH_AT + 14] != recovery.TOUCH_AMBER:
        problems.append("the recovery's touch does not match its picture")
    return problems


def vbmeta_problems(image: bytes) -> list:
    """What the bootloader would not take from this vbmeta image."""
    if image[:4] != b"AVB0":
        return ["the vbmeta image has no header"]
    major, minor, auth_size, _ = struct.unpack_from(">IIQQ", image, 4)
    at, size = struct.unpack_from(">QQ", image, 96)
    flags = struct.unpack_from(">I", image, 120)[0]
    problems = []
    if (major, minor) != (1, 0):
        problems.append(f"vbmeta needs libavb {major}.{minor}, the bootloader is only sure to have 1.0")
    if flags != 1:
        problems.append(f"vbmeta has flags {flags}, not 1 (no hash trees)")
    names, root = set(), False
    at += 256 + auth_size
    end = at + size
    while at + 16 <= end:
        tag, length = struct.unpack_from(">QQ", image, at)
        body = image[at + 16:at + 16 + length]
        if tag == 1:  # hash tree
            name_size = struct.unpack_from(">I", body, 88)[0]
            names.add(body[164:164 + name_size].decode())
        elif tag == 2:  # hash
            name_size = struct.unpack_from(">I", body, 40)[0]
            names.add(body[116:116 + name_size].decode())
        elif tag == 3:  # kernel command line, flag 2: used without hash trees
            root |= bool(struct.unpack_from(">I", body)[0] & 2) and b"root=PARTUUID=" in body
        at += 16 + length
    missing = {"boot", "system", "vendor", "product"} - names
    if missing:
        problems.append(f"vbmeta does not cover {', '.join(sorted(missing))}")
    if not root:
        problems.append("vbmeta does not tell the kernel its root partition")
    return problems


def match_problems(boot: bytes, vbmeta: bytes) -> list:
    """Whether vbmeta was signed with this boot image. The bootloader starts no recovery from another one."""
    auth_size = struct.unpack_from(">Q", vbmeta, 12)[0] if vbmeta[:4] == b"AVB0" else 0
    at, size = struct.unpack_from(">QQ", vbmeta.ljust(256, b"\0"), 96)
    at += 256 + auth_size
    end = at + size
    while at + 16 <= end:
        tag, length = struct.unpack_from(">QQ", vbmeta, at)
        body = vbmeta[at + 16:at + 16 + length]
        if tag == 2:
            covered, _, name_size, salt_size, digest_size = struct.unpack_from(">Q32sIII", body)
            name, rest = body[116:116 + name_size], body[116 + name_size:]
            if name == b"boot":
                salt, digest = rest[:salt_size], rest[salt_size:salt_size + digest_size]
                if hashlib.sha256(salt + boot[:covered]).digest() == digest:
                    return []
        at += 16 + length
    return ["vbmeta was signed with another boot image"]


def image_size(head: bytes, file_size: int) -> int:
    """An image's size on the partition, unpacked when it is a sparse one."""
    if len(head) >= 28 and struct.unpack_from("<I", head)[0] == 0xED26FF3A:
        block, blocks = struct.unpack_from("<II", head, 12)
        return block * blocks
    return file_size


def library(data: bytes) -> tuple:
    """The libraries an ELF file needs, the functions it takes from them, and those it offers."""
    if data[:4] != b"\x7fELF":
        return [], set(), set()
    wide = data[4] == 2
    if wide:
        at, size, count = struct.unpack_from("<Q", data, 40)[0], *struct.unpack_from("<HH", data, 58)
        sections = [struct.unpack_from("<IIQQQQIIQQ", data, at + i * size) for i in range(count)]
    else:
        at, size, count = struct.unpack_from("<I", data, 32)[0], *struct.unpack_from("<HH", data, 46)
        sections = [struct.unpack_from("<10I", data, at + i * size) for i in range(count)]
    needed, wants, offers = [], set(), set()
    for _, kind, _, _, start, length, link, _, _, _ in sections:
        if kind not in (6, 11):
            continue
        text = sections[link][4]

        def name(offset):
            return data[text + offset:data.index(b"\0", text + offset)].decode()

        if kind == 6:  # what the linker reads: 1 is a needed library
            for tag, value in struct.iter_unpack("<qQ" if wide else "<iI", data[start:start + length]):
                if tag == 0:
                    break
                if tag == 1:
                    needed.append(name(value))
        else:
            for symbol in struct.iter_unpack("<IBBHQQ" if wide else "<IIIBBH", data[start:start + length]):
                offset, info, section = (symbol[0], symbol[1], symbol[3]) if wide else (symbol[0], symbol[3], symbol[5])
                if section:
                    offers.add(name(offset))
                elif offset and info >> 4 == 1:  # global, and not weak
                    wants.add(name(offset))
    return needed, wants, offers


def library_problems(names: list, libraries: dict, shims: dict) -> list:
    """The functions the libraries `names` want and nothing they load offers.

    `libraries` has library() of everything in the image, `shims` the adapters
    the linker loads with a library (TARGET_LD_SHIM_LIBS).
    """
    paths = {}
    for path in libraries:
        paths.setdefault(path.rsplit("/", 1)[-1], path)
    problems = []
    for start in names:
        loaded, waiting, offered, gone = set(), [start], set(), []
        while waiting:
            path = waiting.pop()
            if path in loaded:
                continue
            loaded.add(path)
            offered |= libraries[path][2]
            for need in libraries[path][0] + shims.get(path, []):
                if need in paths:
                    waiting.append(paths[need])
                elif path == start:
                    gone.append(need)
        problems += [f"{start} needs {need}, which is not in the image" for need in gone]
        missing = sorted(libraries[start][1] - offered)
        if missing and not gone:
            problems.append(f"{start} needs {', '.join(missing[:5])}, which nothing it loads has")
    return problems


def adapters(board: str) -> dict:
    """TARGET_LD_SHIM_LIBS of a BoardConfig.mk, by image path."""
    found = {}
    for library_path, shim in re.findall(r"^TARGET_LD_SHIM_LIBS\s*[:+]?=\s*(\S+)\|(\S+)", board, re.M):
        found.setdefault(library_path.replace("/vendor/", "VENDOR/").replace("/system/", "SYSTEM/"), []).append(shim)
    return found


def properties(text: str) -> dict:
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))


def pinned() -> dict:
    """The sha256 of each file that is not built here, by its place in vendor."""
    found = {}
    for source in ("files.txt", "widevine.txt"):
        for line in (REPO / "blobs/amber" / source).read_text().splitlines():
            if line and not line.startswith(("#", "url ")):
                *_, destination, sha, _ = line.split(":")
                found[destination] = sha
    return found


def doze_problems(dump: str) -> list:
    """Android would start Doze on a display without a battery. Takes aapt2's dump of the framework's resources."""
    found = re.search(r" bool/config_enableAutoPowerModes\n\s+\(\) (\w+)", dump)
    if found and found[1] == "false":
        return []
    return [f"config_enableAutoPowerModes is {found[1] if found else 'missing'}, not false: Doze is on"]


def brightness_problems(dump: str) -> list:
    """Android's own lowest brightness is too bright at night, and the backlight only goes off at 1."""
    found = re.search(r" integer/config_screenBrightnessSettingMinimum\n\s+\(\) (\d+)", dump)
    if found and found[1] == "1":
        return []
    return [f"config_screenBrightnessSettingMinimum is {found[1] if found else 'missing'}, not 1"]


def framework_dump(apk: bytes, tree: Path) -> str:
    with tempfile.NamedTemporaryFile(suffix=".apk") as copy:
        copy.write(apk)
        copy.flush()
        return subprocess.run([tree / "prebuilts/sdk/tools/linux/bin/aapt2", "dump", "resources", copy.name],
                              capture_output=True, text=True, check=True).stdout


def check(path: Path, vendor: Path, release: str) -> list:
    problems = []
    with zipfile.ZipFile(path) as target:
        files = target.namelist()
        for pattern in MUST_HAVE:
            if not any(re.match(pattern, name) for name in files):
                problems.append(f"missing {pattern}")
        for pattern in MUST_NOT_HAVE:
            problems += [f"has {name}" for name in files if re.match(pattern, name)][:1]
        for name, limit in SIZES.items():
            image = f"IMAGES/{name}.img"
            if image not in files:
                problems.append(f"missing {image}")
                continue
            with target.open(image) as f:
                size = image_size(f.read(28), target.getinfo(image).file_size)
            print(f"{name}: {size / 1e6:.0f} of {limit / 1e6:.0f} MB")
            if size > limit:
                problems.append(f"{name} is {size - limit} bytes too big for its partition")
        if "IMAGES/boot.img" in files:
            image = target.read("IMAGES/boot.img")
            problems += boot_problems(image, (vendor / "zImage-dtb").read_bytes())
            if image[:8] == b"ANDROID!":
                kernel, _, size = struct.unpack_from("<3I", image, 8)
                start = 2048 + (kernel + 2047) // 2048 * 2048
                problems += recovery_problems(image[start:start + size])
        if "IMAGES/vbmeta.img" in files:
            problems += vbmeta_problems(target.read("IMAGES/vbmeta.img"))
            if "IMAGES/boot.img" in files:
                problems += match_problems(target.read("IMAGES/boot.img"), target.read("IMAGES/vbmeta.img"))
        for destination, sha in pinned().items():
            name = f"VENDOR/{destination}"
            if name not in files or hashlib.sha256(target.read(name)).hexdigest() != sha:
                problems.append(f"{name} is not the one in blobs/amber")
        libraries = {name: library(target.read(name)) for name in files
                     if re.match(r"(SYSTEM|VENDOR)/lib/.*\.so$", name)}
        ours = [f"VENDOR/{destination}" for destination in pinned() if destination.endswith(".so")]
        problems += library_problems([name for name in ours if name in libraries], libraries,
                                     adapters((REPO / "sources/device/lenovo/amber/BoardConfig.mk").read_text()))
        manifest = target.read("VENDOR/etc/vintf/manifest.xml").decode() if "VENDOR/etc/vintf/manifest.xml" in files else ""
        for service in ("android.hardware.bluetooth", "android.hardware.boot", "android.hardware.camera.provider",
                        "android.hardware.drm", "android.hardware.media.omx", "android.hardware.sensors"):
            if f"<name>{service}</name>" not in manifest:
                problems.append(f"the vendor manifest has no {service}")
        framework = "SYSTEM/framework/framework-res.apk"
        if framework in files:
            dump = framework_dump(target.read(framework), vendor.parents[2])
            problems += doze_problems(dump) + brightness_problems(dump)
        else:
            problems.append(f"missing {framework}")
        found = {}
        for name in ("SYSTEM/build.prop", "ROOT/default.prop", "VENDOR/build.prop"):
            if name in files:
                found.update(properties(target.read(name).decode()))
        for name, want in (("ro.echo.release", release), ("ro.echo.hostname", "lenovo-display-8-ks"),
                           ("ro.product.first_api_level", "27"), ("ro.hardware.audio.primary", "amber"),
                           ("ro.audio.flinger_standbytime_ms", "4294967295"),
                           ("ro.hardware.egl", "adreno"), ("ro.hardware.gralloc", "msm8953"),
                           ("ro.sf.lcd_density", "300"), ("qcom.bluetooth.soc", "naples_uart"),
                           ("ro.surface_flinger.primary_display_orientation", "ORIENTATION_270"), ("ro.product.vendor.device", "amber")):
            if found.get(name) != want:
                problems.append(f"{name} is {found.get(name)!r}, not {want!r}")
    return problems


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    problems = check(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
    for problem in problems:
        print(f"FAIL {problem}")
    if problems:
        sys.exit(f"amber {sys.argv[3]}: {len(problems)} problem(s)")
    print(f"PASS amber {sys.argv[3]}")


if __name__ == "__main__":
    main()
