# Updates without internet

A display that cannot reach GitHub, for example on a network that only reaches Home Assistant, can take its updates from a folder on your own web server, such as a NAS. The **Firmware** update in Home Assistant and Kiosk Satellite works as before, and the display still checks each release's signature.

This is for displays with Kiosk Satellite. Kiosk Satellite's own updates have [the same option](https://github.com/jxlarrea/kiosk-satellite/blob/main/docs/updates.md#custom-repository).

## 1. Copy the newest release

Run this on a Mac or Linux computer with internet access, inside the folder your web server publishes. Set `BASE` to the folder's address as the display reaches it:

```sh
BASE=http://nas.local/lenovo
REPO=TRusselo/lineageos-lenovo-smart-display-kiosk-satellite
curl -sL "https://api.github.com/repos/$REPO/releases?per_page=100" |
  sed "s#https://github.com/$REPO/releases/download/[^/\"]*/#$BASE/#g" > releases-lenovo.json
TAG=$(grep -m1 -o '"tag_name": *"amber-[^"]*"' releases-lenovo.json | cut -d'"' -f4)
FILE="lineageos-lenovo-smart-display-kiosk-satellite-${TAG#amber-}-amber.zip"
curl -fLO "https://github.com/$REPO/releases/download/$TAG/$FILE"
curl -fLO "https://github.com/$REPO/releases/download/$TAG/$FILE.sig"
```

Run it again for each new release. You can delete older zips.

## 2. Point the display at the folder

```sh
adb shell setprop persist.echo.ota.releases http://nas.local/lenovo/releases-lenovo.json
adb shell echo_service update check
adb shell echo_service update status
```

`update status` then shows the newest release in the folder. The setting stays after restarts and updates. To go back to GitHub:

```sh
adb shell setprop persist.echo.ota.releases '""'
```

## Good to know

- Plain `http://` works. Only a release signed by this project installs, wherever it came from.
- While this is set, the display never asks GitHub.
- A new installation downloads Kiosk Satellite from GitHub. Without internet, install its app with `adb install` and restart the display.
