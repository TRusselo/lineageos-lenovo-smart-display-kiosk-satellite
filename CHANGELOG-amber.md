# Lenovo Smart Display 8 changelog

## 2026.12.9-r2 - 2026-12-31

### Fixed
- **The screen can be much dimmer at night, and the backlight can turn off.** Android stopped every brightness setting at 10 of 255, so 1% was too bright for a dark bedroom and Kiosk Satellite's black screen still glowed. Now 1% is a faint light. At 0%, or with Kiosk Satellite's black screen, the backlight is off, and a tap brings it back. The display does not go to sleep. Android's own brightness slider stops just above off. Found by harryfine.

## 2026.12.9-r1 - 2026-12-30

### From upstream's [crown-2026.12.9](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/releases/tag/crown-2026.12.9)
- Fixed: **Bluetooth LE iBeacon broadcasting and offloaded BLE scan filtering.** The Bluetooth stack was built with Android 11's `BLE_VND_INCLUDED` flag off, so `HCI_BLE_VENDOR_CAP` (`0xFD53`) was never queried and `isMultipleAdvertisementSupported()` always returned `false`. `BLE_VND_INCLUDED` and Bluetooth 5 advertising set count reporting are now enabled, exposing the controller's multi-advertising slots for iBeacon broadcasting in Kiosk Satellite as well as offloaded BLE scan filters and RPA offloading for the Bluetooth proxy.

## 2026.12.8-r4 - 2026-12-30

### Fixed
- **Voice replies no longer fade in after a few seconds of silence.** Android put the speaker into standby after 3 seconds without sound, and the next sound started very soft, so the first word of a reply was almost lost. The speaker now stays on. Bluetooth headphones and speakers still go idle 3 seconds after the last sound. Found by dadiggi and harryfine.

## 2026.12.8-r3 - 2026-12-28

### Fixed
- **Kiosk Satellite shows this image's own name and source.** With Kiosk Satellite 2026.12.42 or newer, Settings > About > System and Home Assistant's Firmware entity say "LineageOS for the Lenovo Smart Display", and the source link opens this repository. They named the Echo Show's image before. Found by scansscans.

## 2026.12.8-r2 - 2026-12-28

### Fixed
- **"System UI keeps stopping" after a restart.** 2026.12.8-r1 told Android that the display has no battery. If that came while the status bar was still working out the battery's remaining time, System UI crashed, and could keep crashing. Found by scansscans on a 10-inch display.
- **Android's Updater can install updates.** On a display without Kiosk Satellite, pressing Install ended in TWRP with a black screen, and nothing was installed. If that happened to you, `adb reboot` brings the display back. Up to 2026.12.8-r1 the Updater cannot install this release either, so [install it by hand](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/blob/main/docs/lenovo-smart-display-8-recovery.md#installing-an-update-by-hand) once. Updates from Kiosk Satellite always worked.
- Without Kiosk Satellite, Android's Updater now checks for free storage before it downloads or resumes an update, and says how much to free. It used to fill the display's storage and then blame the internet connection.
- Android's Updater deletes an update once it is installed, unless you turn that off in its settings. It used to keep it, about 400 MB, which could leave no room for the next one. An update that failed is kept, so you can try it again.

### Changed
- A system update needs about 460 MB of free storage instead of 510 MB. This counts from the update after this one.

## 2026.12.8-r1 - 2026-12-27

### Fixed
- **No more battery at 50%.** The display has no battery, but the driver of its charger chip reports one, so Kiosk Satellite and Home Assistant showed it. Android now knows there is none, and still counts the display as plugged in. Found by scansscans. The old battery entities can stay behind in Home Assistant, where you can delete them.

### Changed
- **Release numbers follow upstream's.** A release has the number of upstream's Echo Show 8 (1st gen) release in it and a count of the builds of it here: 2026.12.8-r1 is the first with 2026.12.8, 2026.12.8-r2 the next. The display's updater knows this order.

## 2026.12.5 - 2026-12-27

### Added
- Widevine at the software level (L3), for apps and websites with protected video. Netflix still refuses the display: it only takes devices certified by Google.

### Updated
- A system update needs about 510 MB of free storage instead of 675 MB. This counts from the update after this one.
- The graphics, camera, sensor, sound and Bluetooth devices, Lenovo's firmware partitions and the wake word service have their own SELinux labels. Nothing changes in use: it prepares for turning SELinux's blocking on. By [jbergler](https://github.com/jbergler).

## 2026.12.4 - 2026-12-26

### Fixed
- Some displays have an Elan touchscreen instead of a Himax one, and their touch was turned by 90 degrees. It now lines up with the picture. Found and confirmed by [OlivierBlain](https://github.com/OlivierBlain). The same is done for FocalTech touchscreens, not tried on a display yet.

## 2026.12.3 - 2026-12-26

### From upstream's [crown-2026.12.8](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/releases/tag/crown-2026.12.8)
- Fixed: **pryond loads Pryon libraries with extra dependencies** ([kiosk-satellite#2146](https://github.com/jxlarrea/kiosk-satellite/issues/2146)). pryond loaded a fixed list of 14 helper libraries before `libpryon.so`, so a Pryon dump from a newer Fire OS build that also linked `libace_common.so` and `libacenna_client.so` reported `"available":true` in `pryond status` and then failed to load. pryond now reads each library's `DT_NEEDED` dependencies directly, reports any missing dependency in `pryond status`, loads every non-system dependency from `/data/pryon/lib` in order and writes load errors to logcat under `pryond`.

### Fixed
- 10-inch display: touch is no longer turned by 90 degrees. By [jbergler](https://github.com/jbergler).
- The "Serial console enabled" notification no longer shows after every start. By [jbergler](https://github.com/jbergler).

## 2026.12.2 - 2026-12-26

### Added
- An installer for Windows, Mac and Linux, from Lenovo's system or the earlier project's ([docs/installer/GUIDE.md](docs/installer/GUIDE.md)). It can also make a plain Android tablet.
- LineageOS's own Updater, in Settings > System, for a display without Kiosk Satellite. It is off while Kiosk Satellite is installed, which shows updates itself. Releases are signed for both.

## 2026.12.1 - 2026-12-26

### Added
- The first LineageOS 18.1 image for the Lenovo Smart Display 8 (SD-8501F, amber). It starts on a display from slot B in about 30 seconds, with sound, touch and Wi-Fi.
- The volume buttons.
- The motion sensor, which turns the picture with the display, and the light and proximity sensors.
- The camera.
- Bluetooth, including sound to headphones and speakers.
- Video decoding in hardware: H.264, HEVC, VP8, VP9, MPEG-2, MPEG-4 and H.263. 1080p plays smoothly.
- TWRP as the recovery, on the screen with touch and over `adb`. A factory reset works through it ([docs/lenovo-smart-display-8-recovery.md](docs/lenovo-smart-display-8-recovery.md)).
- System updates. The display finds new releases on GitHub, and you install them from Home Assistant or Kiosk Satellite. Your settings stay.
- An optional script that gives user storage and the system the space of Lenovo's system. The product partition is now 307 MB, so images fit both ways.

### Fixed
- The first start waited forever for boot control: Lenovo's library wants `sparse_crc32`, which Android 11 only has under another name.
- Nothing could play: the codec service was not in the manifest and had no codec list.
- The screen came up in portrait and went back to it at every start.
- The microphones were too quiet: they are now 24 dB louder in the sound chip. Lower Kiosk Satellite's microphone gain by as much if you had raised it.

### Known gaps
- Video is encoded in software.
- TWRP does not show up as a USB drive (MTP). Use `adb`.
- SELinux is permissive, and adb over USB does not ask for a key.
