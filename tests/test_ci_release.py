#!/usr/bin/env python3
"""The release pipeline: donut's changes reach lidar's copy of its files, a
clash stops, and each release gets the next version."""
import importlib.util
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

CI = Path(__file__).resolve().parent.parent / "scripts/ci"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), CI / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


port = load("port-donut")
version = load("next-release")

DONUT = "sources/device/amazon/donut"
LIDAR = "sources/device/amazon/lidar"
LINES = [f"line {i}\n" for i in range(20)]


class PortDonut(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.git("init", "-q")
        self.write(f"{DONUT}/a.mk", "name donut\n" + "".join(LINES))
        self.write(f"{DONUT}/gone.sh", "x\n")
        self.write(f"{LIDAR}/a.mk", "name lidar\n" + "".join(LINES[:18]) + "ours\n" + LINES[19])
        self.write(f"{LIDAR}/gone.sh", "x\n")
        self.old = self.commit()

    def git(self, *args):
        return subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t@t", *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def write(self, path, text):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        return self.git("rev-parse", "HEAD")

    def test_carries_changes_over_and_keeps_ours(self):
        self.write(f"{DONUT}/a.mk", "name donut\n" + "".join(LINES).replace("line 3\n", "donut fix\n"))
        self.write(f"{DONUT}/donut-new.sh", "echo donut\n")
        (self.root / DONUT / "gone.sh").unlink()
        self.assertEqual(port.port(self.root, self.old, self.commit()), [])
        merged = (self.root / LIDAR / "a.mk").read_text()
        self.assertIn("lidar fix\n", merged)
        self.assertIn("ours\n", merged)
        self.assertEqual((self.root / LIDAR / "lidar-new.sh").read_text(), "echo lidar\n")
        self.assertFalse((self.root / LIDAR / "gone.sh").exists())

    def test_reports_a_clash_and_leaves_the_file(self):
        before = (self.root / LIDAR / "a.mk").read_text()
        self.write(f"{DONUT}/a.mk", "name donut\n" + "".join(LINES).replace("line 18\n", "theirs\n"))
        self.assertEqual(port.port(self.root, self.old, self.commit()), [f"{LIDAR}/a.mk"])
        self.assertEqual((self.root / LIDAR / "a.mk").read_text(), before)

    def test_reports_a_removed_file_lidar_changed(self):
        self.write(f"{LIDAR}/gone.sh", "ours\n")
        self.commit()
        (self.root / DONUT / "gone.sh").unlink()
        self.assertEqual(port.port(self.root, self.old, self.commit()), [f"{LIDAR}/gone.sh"])

    def test_keeps_the_kernel_headers_config(self):
        self.assertEqual(port.rename(b"lineage_donut_defconfig lineage_donut"),
                         b"lineage_donut_defconfig lineage_lidar")


class NextRelease(unittest.TestCase):
    """A release has the number of the upstream release in it, and -r1, -r2 for each build of it here."""

    def test_a_new_upstream_release_starts_at_r1(self):
        first = "# L\n\nIntro.\n\n## Unreleased\n\n### Added\n- x\n\n## 2026.12.2 - 2026-12-26\n\n- old\n"
        text, release = version.release(first, "2026-12-30", "crown-2026.12.9", True)
        self.assertEqual(release, "2026.12.9-r1")
        self.assertIn("## 2026.12.9-r1 - 2026-12-30\n", text)
        self.assertNotIn("Unreleased", text)
        self.assertIn("crown-2026.12.9", version.notes(text))
        self.assertIn("- x\n", version.notes(text))
        self.assertNotIn("- old", version.notes(text))

    def test_our_own_changes_count_up(self):
        text = "# L\n\n## 2026.12.5 - 2026-12-27\n\n- old\n"
        for want in ["2026.12.8-r1", "2026.12.8-r2"] + [f"2026.12.8-r{n}" for n in range(3, 12)]:
            text, release = version.release(text, "2027-01-02", "crown-2026.12.8", False)
            self.assertEqual(release, want)
            self.assertNotIn("upstream", version.notes(text))
        self.assertEqual(version.release(text, "2027-01-02", "crown-2026.12.80", True)[1], "2026.12.80-r1")

    def test_a_release_needs_an_upstream_number(self):
        with self.assertRaises(ValueError):
            version.release("# L\n", "2027-01-02", "", False)

    def test_the_build_takes_these_numbers_only(self):
        pattern = re.search(r'"\$release" =~ (\S+) \]\]', (CI / "build-release.sh").read_text())[1]
        self.assertTrue(re.search(pattern, "2026.12.8-r1") and re.search(pattern, "2026.12.8-r12"))
        for odd in ("2026.12.8", "2026.12.8-r1-dev", "2026.12.8-1", "2026.12.8-r"):
            self.assertFalse(re.search(pattern, odd), odd)



CROWN = """# Echo Show 8 (1st gen) changelog

Intro.

## 2026.12.9 - 2026-12-28

### Added
- **Names resolve** ([#79](https://github.com/u/r/issues/79)). The Show asks an Echo Show. See [Network](docs/echo-show-8.md#network).
### Fixed
- **The camera of this chip** ([#101](https://github.com/u/r/issues/101)). MediaTek.

## 2026.12.8 - 2026-12-25

### Fixed
- **The Show never sleeps.** A wake lock.

### Changed
- **The guide explains DNS.** Text.

## 2026.12.7 - 2026-12-23

### Fixed
- **Already in.** Text.
"""
ATHENA = """# Echo Show 8 (2nd gen) changelog

## 2026.12.6 - 2026-12-28

### Added
- **Names now resolve** ([#79](https://github.com/u/r/issues/79)). Text.

## 2026.12.5 - 2026-12-25

### Fixed
- **The Show never sleeps.** A wake lock.
- **Already in.** Text.

### Changed
- **The guide explains DNS.** Text.
"""


class UpstreamChanges(unittest.TestCase):
    """What upstream changed since the crown release that was in before. An entry applies when the other Echo Show 8,
    which has another chip, has it too."""

    def changes(self, old="crown-2026.12.7", new="crown-2026.12.9"):
        return version.upstream_changes(CROWN, ATHENA, old, new)

    def test_shared_changes_are_imported_from_every_release_in_between(self):
        text = self.changes()
        self.assertIn("- Added: **Names resolve** ", text)
        self.assertIn("- Fixed: **The display never sleeps.** A wake lock.\n", text)
        self.assertNotIn("Already in", text)

    def test_a_change_for_the_echo_is_only_named(self):
        text = self.changes()
        self.assertNotIn("MediaTek", text)
        self.assertIn("- Left out, as they are for the Echo Show 8 itself: The camera of this chip.\n", text)

    def test_guide_changes_are_left_out(self):
        self.assertNotIn("DNS", self.changes())

    def test_the_text_fits_the_display_and_its_links_work(self):
        text = self.changes()
        self.assertIn("The display asks an Echo Show.", text)
        self.assertIn("](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/blob/main/docs/echo-show-8.md#network)", text)

    def test_only_up_to_the_release_that_is_merged(self):
        self.assertNotIn("Names resolve", self.changes(new="crown-2026.12.8"))

    def test_a_release_without_anything_for_the_display_says_so(self):
        text = version.upstream_changes(CROWN, "", "crown-2026.12.8", "crown-2026.12.9")
        self.assertIn("- Nothing in it changes this display.\n", text)

    def test_the_release_carries_them(self):
        text, _ = version.release("# L\n\n## Unreleased\n\n### Fixed\n- ours\n", "2026-12-28", "crown-2026.12.9", True, self.changes())
        notes = version.notes(text)
        self.assertIn("### From upstream's [crown-2026.12.9](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/"
                      "releases/tag/crown-2026.12.9)\n- Added: ", notes)
        self.assertIn("- ours\n", notes)
        self.assertNotIn("Everything in upstream", notes)

    def test_the_pipeline_passes_the_release_that_was_in_before(self):
        script = (CI / "follow-upstream.sh").read_text()
        self.assertLess(script.index("--merged HEAD"), script.index("git merge -q"))
        self.assertIn('next-release.py release "$tag" "$previous"', script)


class FollowUpstream(unittest.TestCase):
    """This repository leaves out the Echos' guides and changelogs. Upstream goes on changing them, which must neither
    stop the pipeline nor bring them back."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.theirs, self.ours = Path(folder.name, "theirs"), Path(folder.name, "ours")
        self.theirs.mkdir()
        self.git(self.theirs, "init", "-q")
        self.write(self.theirs, {"docs/echo.md": "one\n", "docs/credits.md": "all\n", "README.md": "echo\n",
                                 "common/code.sh": "a\n" + "b\n" * 9, "CHANGELOG-crown.md": CROWN.split("## 2026.12.9")[0],
                                 "CHANGELOG-athena.md": "# A\n"}, "crown-2026.12.8")
        subprocess.run(["git", "clone", "-q", self.theirs, self.ours], check=True)
        for name in ("docs/echo.md", "CHANGELOG-crown.md", "CHANGELOG-athena.md"):
            (self.ours / name).unlink()
        root = CI.parent.parent
        self.write(self.ours, {"CHANGELOG-amber.md": "# L\n\n## 2026.12.8-r1 - 2026-12-27\n\n- old\n",
                               "docs/credits.md": "mine\n", "README.md": "lenovo\n", "docs/display.md": "display\n",
                               ".gitattributes": (root / ".gitattributes").read_text(),
                               "scripts/ci/follow-upstream.sh": (CI / "follow-upstream.sh").read_text(),
                               "scripts/ci/next-release.py": (CI / "next-release.py").read_text()})

    def git(self, where, *args):
        return subprocess.run(["git", "-C", where, "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def write(self, where, files, tag=""):
        for name, text in files.items():
            (where / name).parent.mkdir(parents=True, exist_ok=True)
            (where / name).write_text(text)
        self.git(where, "add", "-A")
        self.git(where, "commit", "-qm", "x")
        if tag:
            self.git(where, "tag", tag)

    def follow(self):
        who = {f"GIT_{a}_{b}": "t@t" for a in ("AUTHOR", "COMMITTER") for b in ("NAME", "EMAIL")}
        return subprocess.run(["bash", "scripts/ci/follow-upstream.sh"], cwd=self.ours, capture_output=True, text=True,
                              env={**os.environ, **who, "UPSTREAM": str(self.theirs)})

    def test_their_guides_and_changelogs_stay_out(self):
        self.write(self.theirs, {"docs/echo.md": "two\n", "docs/new-echo.md": "new\n", "docs/credits.md": "more\n",
                                 "README.md": "echo 2\n", "common/code.sh": "a\n" + "b\n" * 9 + "fix\n",
                                 "CHANGELOG-crown.md": CROWN, "CHANGELOG-athena.md": ATHENA,
                                 "CHANGELOG-new.md": "# N\n"}, "crown-2026.12.9")
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(sorted(self.git(self.ours, "ls-files", "docs", "CHANGELOG*").split()),
                         ["CHANGELOG-amber.md", "docs/credits.md", "docs/display.md"])
        self.assertEqual((self.ours / "docs/credits.md").read_text(), "mine\n")
        self.assertEqual((self.ours / "README.md").read_text(), "lenovo\n")
        self.assertTrue((self.ours / "common/code.sh").read_text().endswith("fix\n"))
        self.assertEqual(self.git(self.ours, "status", "--porcelain"), "")
        self.assertEqual(len(self.git(self.ours, "log", "-1", "--format=%P").split()), 2)
        notes = version.notes((self.ours / "CHANGELOG-amber.md").read_text())
        self.assertIn("- Added: **Names resolve** ", notes)     # still read from upstream's changelogs

    def test_a_clash_in_the_code_still_stops_it(self):
        self.write(self.ours, {"common/code.sh": "ours\n" + "b\n" * 9})
        self.write(self.theirs, {"docs/echo.md": "two\n", "common/code.sh": "theirs\n" + "b\n" * 9}, "crown-2026.12.9")
        before = self.git(self.ours, "rev-parse", "HEAD")
        done = self.follow()
        self.assertEqual(done.returncode, 1)
        self.assertIn("common/code.sh", done.stderr)
        self.assertNotIn("docs/echo.md", done.stderr)
        self.assertEqual(self.git(self.ours, "rev-parse", "HEAD"), before)


if __name__ == "__main__":
    unittest.main()
