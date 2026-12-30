# Credits

## This display

- **[jxlarrea](https://github.com/jxlarrea)** wrote [Kiosk Satellite](https://github.com/jxlarrea/kiosk-satellite) and the [LineageOS Echo Kiosk Satellite Edition](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite), which this is a port of. EchoService, `pryond`, the system updates and the Kiosk Satellite layer come from there.
- **[R0rt1z2](https://github.com/R0rt1z2)** made the LineageOS 18.1 base of that project, in [amazon-oss](https://github.com/amazon-oss), and the TWRP for the Echo Show 8 (1st gen) that this display's recovery is made from.
- **[jbergler](https://github.com/jbergler)** got the 10-inch display running, fixed its touch, and labeled the device nodes for SELinux.
- **[OlivierBlain](https://github.com/OlivierBlain)** found and confirmed the Elan touchscreen.
- **[scansscans](https://github.com/scansscans)** tests on the 10-inch display, and found the battery that is not there and the System UI crash.
- **[PavelZ-creator](https://github.com/PavelZ-creator)** found and confirmed the third size of user storage.
- **[dadiggi](https://github.com/dadiggi)** and **[harryfine](https://github.com/harryfine)** found why voice replies faded in, and the fix.
- The Android Things project at Google published the kernel source.

## The Echo code in this repository

Upstream's code for the Echos is still here so that its releases merge. [Upstream's credits](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/blob/main/docs/credits.md) name everyone behind it, among them [bengris32](https://github.com/bengris32), [hkfuertes](https://github.com/hkfuertes), [meiser79](https://github.com/meiser79), [ulilaun](https://github.com/ulilaun), [xyz](https://github.com/xyzz), [k4y0z](https://github.com/chaosmaster), [bboe](https://github.com/bboe) and [Gamer92000](https://github.com/Gamer92000).

### SpeexDSP

It includes the echo canceller of the Echo Shows, which uses [SpeexDSP](https://gitlab.xiph.org/xiph/speexdsp)'s linear echo canceller below 1 kHz, by the Xiph.Org Foundation and Jean-Marc Valin among others. It is in `common/audio/amznaec/speexdsp` under its BSD license, in `COPYING` there.
