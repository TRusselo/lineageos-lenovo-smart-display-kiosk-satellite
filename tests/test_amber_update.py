#!/usr/bin/env python3
"""The release zip: TWRP installs it, and EchoService recognises it."""
import hashlib
import importlib
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
pack = importlib.import_module("pack-amber-update")
SERVICE = (ROOT / "common/echo-service/src/me/jxl/echo/service/SystemUpdate.java").read_text()

RAW = {"boot": b"B" * 9000, "vbmeta": b"V" * 8192, "vendor": b"N" * 12288, "product": b"P" * 4096,
       "system": b"S" * 4096 + b"\0" * 8192 + b"\1\2\3\4" * 1024}


def sparse(chunks, blocks):
    head = struct.pack("<IHHHHIIII", 0xED26FF3A, 1, 0, 28, 12, 4096, blocks, len(chunks), 0)
    return head + b"".join(struct.pack("<HHII", kind, 0, count, 12 + len(data)) + data for kind, count, data in chunks)


class Package(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        with zipfile.ZipFile(self.dir / "img.zip", "w") as images:
            for name, data in RAW.items():
                if name == "system":
                    data = sparse([(0xCAC1, 1, b"S" * 4096), (0xCAC3, 2, b""), (0xCAC2, 1, b"\1\2\3\4")], 4)
                images.writestr(f"{name}.img", data)
            images.writestr("userdata.img", b"never")
        self.zip = self.dir / "update.zip"
        (self.dir / "build.prop").write_text("ro.build.date.utc=1798240921\nro.lineage.build.version=18.1\n"
                                             "ro.lineage.releasetype=UNOFFICIAL\nro.other=1\n")
        pack.pack(self.dir / "img.zip", "2026.12.1", self.dir / "build.prop", self.zip)
        # A display: a file for each partition, and the two programs that ask about them.
        self.slot = self.dir / "slot"
        self.slot.mkdir()
        for name in RAW:
            (self.slot / name).write_bytes(b"old!" * 8192)
        tools = self.dir / "bin"
        tools.mkdir()
        for name, text in (("getprop", 'echo "${DEVICE:-amber}"'), ("blockdev", 'stat -c %s "$2"'), ("umount", ":")):
            (tools / name).write_text(f"#!/bin/sh\n{text}\n")
            (tools / name).chmod(0o755)
        with zipfile.ZipFile(self.zip) as made:
            self.updater = self.dir / "update-binary"
            self.updater.write_bytes(made.read("META-INF/com/google/android/update-binary"))

    def install(self, **env):
        return subprocess.run(["sh", self.updater, "3", "1", self.zip], capture_output=True, text=True,
                              env={**os.environ, "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}",
                                   "AMBER_SLOT": str(self.slot), **env})

    def untouched(self):
        return all((self.slot / name).read_bytes() == b"old!" * 8192 for name in RAW)

    def test_writes_every_image_whole(self):
        done = self.install()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        for name, data in RAW.items():
            self.assertEqual((self.slot / name).read_bytes()[:len(data)], data, name)

    def test_boot_and_vbmeta_go_last(self):
        """The recovery stays startable until everything else is in place."""
        said = self.install().stdout
        order = re.findall(r"Writing (\w+)", said)
        self.assertEqual(set(order[:3]), {"system", "vendor", "product"})
        self.assertEqual(order[3:], ["boot", "vbmeta"])

    def test_refuses_another_device(self):
        self.assertNotEqual(self.install(DEVICE="crown").returncode, 0)
        self.assertTrue(self.untouched())

    def test_refuses_a_partition_too_small(self):
        (self.slot / "product").write_bytes(b"x" * 100)
        done = self.install()
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("product", done.stdout)
        self.assertEqual((self.slot / "system").read_bytes(), b"old!" * 8192)

    def test_refuses_a_damaged_zip(self):
        damaged = self.dir / "damaged.zip"
        with zipfile.ZipFile(self.zip) as good, zipfile.ZipFile(damaged, "w") as bad:
            for name in good.namelist():
                bad.writestr(name, b"other" if name == "vendor.img" else good.read(name))
        self.zip = damaged
        self.assertNotEqual(self.install().returncode, 0)
        self.assertTrue(self.untouched())

    def test_twrp_update_knows_when_the_system_was_written(self):
        """common/ota/twrp-update.sh stays in TWRP after a failure behind this line."""
        marker = re.search(r'grep -q "([^"]+)" "\$OUT"', (ROOT / "common/ota/twrp-update.sh").read_text()).group(1)
        self.assertIn(marker, self.install().stdout)
        self.assertNotIn(marker, self.install(DEVICE="crown").stdout)

    def test_a_write_that_fails_is_noticed(self):
        """Even when the partition already holds the same image, which reads back right."""
        for name, data in RAW.items():
            (self.slot / name).write_bytes(data)
        (self.slot / "vendor").chmod(0o444)
        done = self.install()
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("vendor", done.stdout)

    def test_errors_do_not_overwrite_the_log(self):
        """twrp-update.sh sends output and errors to one file, opened without append."""
        noisy = self.dir / "bin/unzip"
        noisy.write_text(f'#!/bin/sh\necho "an error long enough to cover a line" >&2\nexec {shutil.which("unzip")} "$@"\n')
        noisy.chmod(0o755)
        with open(self.dir / "out", "w") as log:
            subprocess.run(["sh", self.updater, "3", "1", self.zip], stdout=log, stderr=log,
                           env={**os.environ, "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}",
                                "AMBER_SLOT": str(self.slot)})
        self.assertIn("Patching system image", (self.dir / "out").read_text())

    def test_echo_service_recognises_it(self):
        names = dict(re.findall(r'String (METADATA|RELEASE_PROP|UPDATE_BINARY) = "([^"]+)"', SERVICE))
        with zipfile.ZipFile(self.zip) as made:
            self.assertIn("pre-device=amber\n", made.read(names["METADATA"]).decode())
            release = made.read(names["RELEASE_PROP"]).decode()
            self.assertIn("ro.echo.release=2026.12.1\n", release)
            self.assertIn("ro.build.date.utc=1798240921\n", release)
            self.assertNotIn("ro.other", release)
            self.assertIn(names["UPDATE_BINARY"], made.namelist())
            self.assertNotIn("userdata.img", made.namelist())
            self.assertEqual(hashlib.sha256(made.read("system.img")).digest(), hashlib.sha256(RAW["system"]).digest())


class Published(unittest.TestCase):
    """What the display looks for is what the pipeline publishes."""
    def test_the_repository(self):
        publish = (ROOT / "scripts/ci/publish.py").read_text()
        repository = re.search(r'"GITHUB_REPO", "([^"]+)"', publish).group(1)
        self.assertIn(f'"https://api.github.com/repos/{repository}/releases?per_page=100"', SERVICE)
        self.assertIn('tag = f"amber-{release}"', publish)

    def test_one_zip_with_the_codename(self):
        build = (ROOT / "scripts/ci/build-release.sh").read_text()
        publish = (ROOT / "scripts/ci/publish-release.sh").read_text()
        name = re.search(r'^name="([^"]+)"', build, re.M).group(1).replace("$release", "R")
        self.assertEqual(name, re.search(r'^name="([^"]+)"', publish, re.M).group(1).replace("$RELEASE", "R"))
        self.assertTrue(name.endswith("-R-amber.zip"), name)

    def test_signing(self):
        with tempfile.TemporaryDirectory() as folder:
            key, image = Path(folder) / "key.pem", Path(folder) / "x-amber.zip"
            image.write_bytes(b"zip")
            subprocess.run(["openssl", "genrsa", "-out", key, "2048"], check=True, capture_output=True)
            done = subprocess.run([ROOT / "scripts/sign-release.sh", image], capture_output=True, text=True,
                                  env={**os.environ, "LIDAR_OTA_KEY": str(key)})
        # Another key: it signs, and then finds that the display would refuse it.
        self.assertNotIn("codename", done.stderr)
        self.assertNotEqual(done.returncode, 0)

    def test_android_accepts_the_zip_too(self):
        """RecoverySystem.verifyPackage: a signature over the whole zip, kept in its comment."""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            key, cert, image = folder / "key.pem", folder / "cert.pem", folder / "x-amber.zip"
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=t", "-days", "9",
                            "-keyout", key, "-out", cert], check=True, capture_output=True)
            public = subprocess.run(["openssl", "x509", "-in", cert, "-pubkey", "-noout"], check=True, capture_output=True).stdout
            (folder / "pub.pem").write_bytes(public)
            with zipfile.ZipFile(image, "w") as made:
                made.writestr("a", b"content")
            for _ in range(2):  # a publish job that runs again must not sign twice
                done = subprocess.run([ROOT / "scripts/sign-release.sh", image], capture_output=True, text=True,
                                      env={**os.environ, "LIDAR_OTA_KEY": str(key), "OTA_PUBLIC": str(folder / "pub.pem"),
                                           "OTA_CERT": str(cert)})
                self.assertEqual(done.returncode, 0, done.stderr)
            data = image.read_bytes()
            start, magic, size = struct.unpack("<HHH", data[-6:])
            self.assertEqual(magic, 0xFFFF)
            end = len(data) - size - 22
            self.assertEqual(data[end:end + 4], b"PK\5\6")
            self.assertEqual(struct.unpack_from("<H", data, end + 20)[0], size)
            self.assertNotIn(b"PK\5\6", data[end + 4:])
            (folder / "cms").write_bytes(data[-start:-6])
            (folder / "signed").write_bytes(data[:end + 20])
            check = subprocess.run(["openssl", "cms", "-verify", "-binary", "-inform", "DER", "-in", folder / "cms", "-content",
                                    folder / "signed", "-CAfile", cert, "-purpose", "any", "-out", "/dev/null"], capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stderr)
            with zipfile.ZipFile(image) as made:
                self.assertIsNone(made.testzip())
            self.assertEqual((folder / "x-amber.zip.sha256").read_text().split()[0], hashlib.sha256(data).hexdigest())

    def test_the_image_trusts_the_release_certificate(self):
        def modulus(*args):
            return subprocess.run(["openssl", *args, "-noout"], capture_output=True, text=True, check=True).stdout
        folder = ROOT / "common/ota"
        cert = subprocess.run(["openssl", "x509", "-in", folder / "release-key.x509.pem", "-pubkey", "-noout"],
                              capture_output=True, text=True, check=True).stdout
        self.assertEqual(cert.split(), (folder / "release-key.pem").read_text().split())
        patch = next((ROOT / "patches/amber/build/make").glob("*.patch")).read_text()
        self.assertIn("+$(LOCAL_BUILT_MODULE): PRIVATE_CERT := $(OTA_CERTIFICATE)", patch)
        self.assertIn("release-key.x509.pem", patch)

    def test_the_list_for_lineage_updater(self):
        lister = importlib.import_module("list-amber-update")
        with tempfile.TemporaryDirectory() as folder:
            image = Path(folder) / "x-R-amber.zip"
            with zipfile.ZipFile(image, "w") as made:
                made.writestr("META-INF/com/kiosk-satellite/release.prop", "ro.echo.release=2026.12.2\nro.build.date.utc=1798240921\n"
                              "ro.lineage.build.version=18.1\nro.lineage.releasetype=UNOFFICIAL\n")
            found = lister.listed(image, "o/r")
            size = image.stat().st_size
        self.assertEqual(found["response"], [{
            "datetime": 1798240921, "filename": "x-R-amber.zip", "id": found["response"][0]["id"], "romtype": "UNOFFICIAL",
            "size": size, "version": "18.1", "url": "https://github.com/o/r/releases/download/amber-2026.12.2/x-R-amber.zip"}])
        self.assertRegex(found["response"][0]["id"], r"^[0-9a-f]{64}$")
        device = (ROOT / "device/amber/device.mk").read_text()
        # In the app itself: Android refuses a property of more than 91 bytes, and this has 112.
        patch = next((ROOT / "patches/amber/packages/apps/Updater").glob("0001*")).read_text()
        self.assertRegex(patch, r'(?m)^\+ +<string name="updater_server_url" translatable="false">https://github.com/TRusselo'
                                r'/lineageos-lenovo-smart-display-kiosk-satellite/releases/latest/download/updates.json<')
        for name, value in re.findall(r"^\s+([a-z][\w.]+)=(\S+?) ?\\?$", device, re.M):
            self.assertLessEqual(len(value), 91, name)
        self.assertIn("updates.json", (ROOT / "scripts/ci/publish-release.sh").read_text())

    def test_only_amber_gets_the_updater(self):
        self.assertIn('"Updater",', (ROOT / "common/Android.bp").read_text())
        patch = next((ROOT / "patches/amber/packages/apps/Updater").glob("0001-*.patch")).read_text()
        self.assertIn("+LOCAL_PACKAGE_NAME := KioskUpdater", patch)
        self.assertIn("KioskUpdater", (ROOT / "device/amber/device.mk").read_text())

    def test_the_updater_is_off_in_a_kiosk_and_on_in_a_tablet(self):
        for switch, want in (("", "disable-user --user 0"), ("1", "disable-user --user 0"), ("0", "enable --user 0")):
            with tempfile.TemporaryDirectory() as folder:
                folder = Path(folder)
                for name, text in (("getprop", f"echo {switch}"), ("id", "echo 0"), ("curl", "exit 1"), ("sleep", ":"),
                                   ("pm", f'echo "$@" >>{folder}/pm.log; [ "$1" != path ] || [ "$2" != me.jxl.kiosk_satellite ]')):
                    (folder / name).write_text(f"#!/bin/sh\n{text}\n")
                    (folder / name).chmod(0o755)
                subprocess.run(["sh", ROOT / "common/init/ks-install.sh"], capture_output=True,
                               env={"PATH": f"{folder}:{os.environ['PATH']}"})
                calls = (folder / "pm.log").read_text().splitlines()
                self.assertIn(f"{want} org.lineageos.updater", calls)
                if switch == "0":
                    self.assertNotIn("path me.jxl.kiosk_satellite", calls)
                else:  # before it waits for Wi-Fi
                    self.assertLess(calls.index(f"{want} org.lineageos.updater"), len(calls))

    def test_both_projects_share_the_key(self):
        """The pipelines sign with one private key."""
        self.assertEqual((ROOT / "common/ota/release-key.pem").read_text(),
                         (ROOT / "common/dot/ota/release-key.pem").read_text())



class SpareRoom(unittest.TestCase):
    """The installer writes straight out of the zip, and user storage can be only 1 GB."""
    root = Path(__file__).resolve().parent.parent

    def test_an_update_asks_for_less_spare_room_than_on_an_echo(self):
        prop = (self.root / "sources/device/lenovo/amber/system.prop").read_text()
        self.assertIn("\nro.echo.ota.spare_mb=50\n", prop)

    def test_the_updater_reads_it_and_the_echos_keep_theirs(self):
        java = (self.root / "common/echo-service/src/me/jxl/echo/service/SystemUpdate.java").read_text()
        self.assertIn('SystemProperties.getInt("ro.echo.ota.spare_mb", 256)', java)
        self.assertIn("size + SPARE_MB * 1024 * 1024", java)

    def patch(self):
        """What our patches add to Android's own updater, by file."""
        added = {}
        for file in sorted((self.root / "patches/amber/packages/apps/Updater").glob("*.patch")):
            for part in file.read_text().split("\ndiff --git ")[1:]:
                name = part.split(" b/", 1)[1].split("\n", 1)[0].rsplit("/", 1)[-1]
                added[name] = added.get(name, "") + "\n".join(
                    line[1:] for line in part.splitlines() if line.startswith("+") and not line.startswith("+++"))
        return added

    def test_androids_own_updater_counts_the_same_room(self):
        utils = self.patch().get("Utils.java", "")
        self.assertIn('SystemProperties.getInt("ro.echo.ota.spare_mb", 256)', utils)
        self.assertIn("getUsableSpace()", utils)

    def test_androids_own_updater_looks_before_it_downloads(self):
        added = self.patch()
        # Both buttons, and Resume in the notification, which goes past them.
        self.assertEqual(added.get("UpdatesListAdapter.java", "").count("if (warnNoSpace("), 2)
        self.assertIn("Utils.missingSpace(mContext, update, true) > 0", added.get("UpdaterController.java", ""))

    def test_androids_own_updater_does_not_blame_the_internet_for_a_full_display(self):
        added = self.patch()
        self.assertIn("R.string.snack_download_no_space", added.get("UpdatesActivity.java", ""))
        self.assertIn("R.string.download_no_space_notification", added.get("UpdaterService.java", ""))
        for name in ("snack_download_no_space", "download_no_space_notification", "no_space_title", "no_space_message"):
            self.assertIn(f'<string name="{name}">', added["strings.xml"])

    def test_androids_own_updater_deletes_an_installed_update(self):
        added = self.patch()
        # After the restart, without opening the app, and unless someone turned it off.
        self.assertIn("Utils.cleanupDownloadsDir(context)", added.get("UpdaterReceiver.java", ""))
        self.assertIn("PREF_AUTO_DELETE_UPDATES, true)", added.get("UpdatesActivity.java", ""))
        self.assertIn("PREF_AUTO_DELETE_UPDATES, true)", added.get("Utils.java", ""))
        # A failed one is kept for another try: the system is still older than the zip.
        self.assertIn("buildTimestamp >= updateTimestamp && deleteUpdates", added["Utils.java"])

    def test_androids_own_updater_installs_through_our_script(self):
        """TWRP has no /cache here, so it cannot read the map of the zip that Android's RecoverySystem leaves there."""
        installer = self.patch().get("UpdateInstaller.java", "")
        self.assertIn('new File("/cache/recovery/openrecoveryscript")', installer)
        self.assertIn('new File("/system/etc/echo-ota/twrp-update.sh")', installer)
        self.assertIn('"cmd ECHO_OTA_DIR=" + dir + " /sbin/sh " + script', installer)
        self.assertIn('.reboot("recovery")', installer)
        self.assertIn("Utils.takeInstallResult(context)", self.patch()["UpdaterReceiver.java"])

    def test_our_script_takes_the_zip_from_the_updaters_folder(self):
        for code, want in ((0, "ok"), (7, "failed updater exited with 7")):
            with tempfile.TemporaryDirectory() as folder:
                folder = Path(folder)
                (folder / "install").mkdir()
                (folder / "a release.zip").write_bytes(b"zip")
                (folder / "install/update.zip").symlink_to(folder / "a release.zip")
                for name, text in (("install/update-binary", f'cat "$3" >"{folder}/read"; exit {code}'),
                                   ("getprop", "echo 3.7.0_9-0"), ("reboot", f': >"{folder}/rebooted"')):
                    (folder / name).write_text(f"#!/bin/sh\n{text}\n")
                    (folder / name).chmod(0o755)
                line = f"ECHO_OTA_DIR={folder}/install sh {self.root}/common/ota/twrp-update.sh"
                subprocess.run(["sh", "-c", line], check=True, env={**os.environ, "ECHO_OTA_TMP": str(folder),
                               "ECHO_OTA_REBOOT": f"{folder}/reboot", "ECHO_OTA_GETPROP": f"{folder}/getprop"})
                self.assertEqual((folder / "install/result").read_text().strip(), want)
                self.assertEqual((folder / "read").read_bytes(), b"zip")
                self.assertTrue((folder / "rebooted").exists() and (folder / "a release.zip").exists())


if __name__ == "__main__":
    unittest.main()
