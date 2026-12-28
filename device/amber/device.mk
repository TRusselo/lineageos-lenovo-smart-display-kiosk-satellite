#
# What the Lenovo Smart Display 8 gets on top of its own device tree in
# sources/device/lenovo/amber, which inherits this file. stage-tree.sh
# copies device/amber/ to device/kiosk-satellite/amber in the tree.
#

# The network name EchoService gives the display: lenovo-display-8-ks and the
# end of its serial.
PRODUCT_SYSTEM_DEFAULT_PROPERTIES += \
    ro.echo.hostname=lenovo-display-8-ks

# Media volume 8 of 15 on a fresh install, which Kiosk Satellite shows as 50%.
PRODUCT_PROPERTY_OVERRIDES += \
    ro.config.media_vol_default=8

# LineageOS's own Updater, for a display without Kiosk Satellite
# (common/init/ks-install.sh turns it on and off). It reads the list
# scripts/list-amber-update.py makes for the newest release. The address is
# in the app (patches/amber/packages/apps/Updater): too long for a property.
PRODUCT_PACKAGES += \
    KioskUpdater

# What Kiosk Satellite calls this image and links as its source, instead of
# upstream's (https://kiosksatellite.com/docs/custom-roms/).
PRODUCT_COPY_FILES += \
    device/kiosk-satellite/amber/rom.json:$(TARGET_COPY_OUT_SYSTEM)/etc/kiosk-satellite/rom.json
