# More storage

**This is optional.** Every release also fits the partitions Lenovo made. Do it to get twice the space for apps, files and updates.

The display has 4 GB, split in two so that it can hold two systems. LineageOS uses one half. Repartitioning gives it most of the other half too:

| | Before | After |
|---|---|---|
| Your apps and files | about 1 GB | about 2.1 GB, a little more on some displays |
| System | 512 MB | 768 MB, room for later releases |
| The display's second system | 1140 MB | – |

> [!NOTE]
> **Updates need about 460 MB of free user storage, with or without repartitioning.** The display downloads each update there first. With Lenovo's partitions that is almost half of all the space, so a few larger apps can block an update. After repartitioning there is usually enough, but you still have to leave that much free. [How updates use the space](lenovo-smart-display.md#free-space-for-updates)

## With the installer

Connect a display that runs LineageOS over USB, then run:

```bash
lenlin repartition
```

It copies your apps and settings to your computer, changes the partitions, installs LineageOS again and puts everything back. You can also type `repartition` when it asks during an installation. [More about the command](installer/GUIDE.md#lenlin-repartition).

- **Keep the power and the cable in.** If the power fails in the one second that matters, the installer guides you through a repair.
- **It removes the second system from the display.** That is usually Lenovo's. With the copy the installer made of it, [`lenlin restore`](installer/GUIDE.md#going-back-to-lenovos-system) can put it back.
- If the display has a layout the installer does not know, it changes nothing and says so. Please [report it](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/issues/new).

## By hand

For developers. The script is for a display that runs LineageOS from slot B. **It erases user storage and keeps nothing,** so export Kiosk Satellite's settings first. You need Python 3, and `adb` and `fastboot` in your `PATH`.

1. See what would change. This writes nothing:

   ```bash
   ./scripts/repartition-amber.py show
   ```

2. Repartition and install the image. It asks you to type `ERASE` first:

   ```bash
   ./scripts/repartition-amber.py write lineageos-lenovo-smart-display-kiosk-satellite-RELEASE-amber.zip
   ```

A partition table that goes wrong can keep the display from reaching fastboot. It then has to be repaired in Qualcomm's emergency mode (EDL). The script checks what it wrote and puts the old table back if it does not match.

## What changes

| Partition | Lenovo's | New |
|---|---|---|
| `system` | 512 MB | 768 MB |
| `vendor` | 128 MB | 128 MB |
| `oem` (product) | 500 MB | 307 MB |
| The other slot's three | 1140 MB | – |
| `userdata` | about 1080 MB | about 2100 MB |

Displays come with one of two layouts: user storage is in the middle on one and at the end on the other. Where it is at the end, its size depends on the display's storage chip. Both tools know both layouts, keep the end of user storage where it is, and refuse a display with any other. The bootloader, the keys and the factory data stay where they are.

Never copy a partition table from one display to another, or write back an old copy. The bootloader changes the table whenever it changes the active slot, so the tools always work from the display's own.
