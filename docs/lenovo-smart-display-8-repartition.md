# More storage on the Lenovo Smart Display 8

**This is optional.** Every image also fits the partitions Lenovo made. Do it to get twice the storage for apps and files.

The display has 4 GB, split in two so that it can hold two systems. This system uses one half. Repartitioning gives it most of the other half, where Lenovo's system was:

| Partition | Lenovo's | New |
|---|---|---|
| System | 512 MB | 768 MB |
| Vendor | 128 MB | 128 MB |
| Product (`oem_b`) | 500 MB | 307 MB |
| The other system | 1140 MB | – |
| User storage | about 1080 MB | about 2100 MB |

The larger system partition is room for later releases.

**The easy way is [the installer](installer/GUIDE.md).** Type `repartition` when it asks during the installation, or run `lenlin repartition` later on a display that already runs LineageOS. The second way keeps your apps and settings: they are copied to your computer and put back at the end. The steps below do it by hand for a display that runs from slot B, and keep nothing.

## Before you start

- **By hand, it erases user storage.** Kiosk Satellite, its settings and all files are gone, and you set the display up again. Export Kiosk Satellite's settings first, on its web page at `http://<the display's address>:2324`.
- **It removes Lenovo's system** from the display.
- **A partition table that goes wrong can keep the display from reaching fastboot.** It then has to be repaired in Qualcomm's emergency mode (EDL). The script checks what it wrote and puts the old table back if it does not match, but do not unplug the display while it works.
- An image from before 2026-12-25 does not fit: its product partition was 500 MB. The script checks this before it writes anything.

## Steps

The display must already run this system and be connected over USB. You need Python 3, and `adb` and `fastboot` in your `PATH`.

1. See what would change. This writes nothing:

   ```bash
   ./scripts/repartition-amber.py show
   ```

2. Repartition and install the image:

   ```bash
   ./scripts/repartition-amber.py write lineageos-lenovo-smart-display-kiosk-satellite-RELEASE-amber.zip
   ```

   It asks you to type `ERASE` first. Then it writes the table, restarts into fastboot, installs the image, erases user storage and starts the display.

## Two layouts

Displays come with one of two partition layouts: user storage is in the middle on one and at the end on the other. Where it is at the end, its size depends on the display's storage chip. The script knows both, keeps the end of user storage where it is, moves only the partitions in the table above, and refuses a display with any other layout. The bootloader, the keys and the factory data stay where they are.

Never copy a partition table from one display to another, or write back an old copy. The bootloader changes the table whenever it changes the active slot, so the script always works from the display's own.
