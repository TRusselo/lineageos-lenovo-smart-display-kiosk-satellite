# Building

One LineageOS 18.1 source tree, with this project's layer and patches put on top before each build. You need Linux, Docker, about 300 GB of disk space, and 20 GB of memory for the build.

You do not have to build anything to use the display. See [the installer](installer/GUIDE.md).

## Making an image

```sh
make docker
make sync
CLEAN=1 make amber
docker logs -f lineage-18.1-amber-build
```

The build is done when the log says `#### build completed successfully`. Then check the image:

```sh
make check DEVICE=amber
```

| Setting | What it does |
|---|---|
| `ECHO_WORKSPACE=/path` | Where the source, cache and output go, instead of `workspace` here |
| `CLEAN=1` | Empties the output folder first. It needs all changes committed |
| `BUILD_CPUS`, `BUILD_MEMORY`, `BUILD_JOBS`, `BUILD_HIGHMEM_JOBS` | How much of the computer a build may use. By default half of the processors and memory. If it runs out of memory, lower `BUILD_JOBS` |

`make test` runs the checks that need no build. The installer has [its own tests](../installer/tests).

## What is not in this repository

`scripts/extract-amber-blobs.sh` runs as part of the build and gets these. Each is checked against its checksum:

| Files | From | Listed in |
|---|---|---|
| Graphics, camera, Bluetooth, sound settings and firmware | Lenovo's public firmware | `blobs/amber/files.txt`, `firmware.txt` |
| Widevine | LineageOS's files of another device | `blobs/amber/widevine.txt` |
| The recovery | R0rt1z2's TWRP for the Echo Show 8, changed to fit | `blobs/amber/firmware.txt` |
| The kernel | Built separately: [kernel/amber](../kernel/amber/README.md) | `blobs/amber/kernel.txt` |

Outside this project's own server, put the kernel package and TWRP in `workspace/downloads/amber/` yourself.

## Where things are

| Path | What it holds |
|---|---|
| `sources/device/lenovo/amber/` | The display's device tree: sound, sensors, buttons, camera, Bluetooth |
| `device/amber/` | What the display adds to the Kiosk Satellite layer |
| `patches/amber/`, `patches/common/` | Patches to LineageOS, by project |
| `blobs/amber/` | The lists of files that are not in this repository |
| `kernel/amber/` | The kernel's configuration and patches |
| `common/` | The Kiosk Satellite layer, shared with upstream |
| `installer/` | The installer, `lenlin` |
| `scripts/`, `scripts/ci/` | Building, checking, signing and releasing |

Everything else named after an Echo (`crown`, `biscuit`, `athena` and so on) is upstream's. It stays so that upstream's releases merge.

## Releases

A private GitLab server makes them:

1. It takes the newest changes from this repository, and upstream's newest `crown` release if there is one. Upstream's own guides and changelogs are left out (`scripts/ci/follow-upstream.sh`).
2. It gives [CHANGELOG-amber.md](../CHANGELOG-amber.md) the next number: upstream's, and `-r1`, `-r2` and so on for the builds of it here.
3. It builds, checks and signs the image, and publishes it on GitHub, tagged `amber-` and the number.

`FORCE=1` builds without a new upstream release. `PUBLISH=0` stops after the checks.

Displays only install a release that is signed with this project's key. An image you build yourself can be installed [by hand](install-by-hand.md), or in TWRP.

Tags such as `lenlin-0.3.5` make GitHub build the installer and put it in the `installer` release.
