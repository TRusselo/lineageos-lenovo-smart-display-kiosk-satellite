# Amazon's wake words

The display can listen for "Alexa", "Amazon", "Computer" or "Echo" with the engine Amazon's Echo devices use, called Pryon. A small service in the image, `pryond`, runs it for Kiosk Satellite. Everything happens on the display.

**You need your own copy of Amazon's files.** They belong to Amazon, so they are not in the image, and this project does not offer or link them. Without them, use one of the engines Kiosk Satellite comes with.

## 1. Get the folder ready

The files come from the system of an Echo you own. `pryond` needs the 32-bit libraries. Put them in one folder like this:

```
pryon/
├── lib/                    the engine: libpryon.so and the libraries it needs
├── models/
│   ├── alexa-en-US/        one folder for each model, with its pryon.manifest
│   └── computer-en-US/
└── locales.txt             which models each language uses
```

`locales.txt` has one line for each language: the language, then its models. For example:

```
en-US alexa-en-US computer-en-US
en-GB alexa-en-GB computer-en-US
```

A model that is not in `locales.txt` is not offered. Which words you can choose depends on the models you have.

## 2. Put it on the display

**With the installer:** connect the display over USB, started, and run:

```bash
lenlin wakeword FOLDER
```

It checks the folder, copies it and tells you whether the display can use it. During a new installation, `lenlin setup --wakeword FOLDER` does it along with the rest. [How to run lenlin](installer/GUIDE.md#commands-and-options).

**By hand,** from inside your `pryon` folder:

```bash
adb root
adb push lib models locales.txt /data/pryon/
adb shell chmod -R a+rX /data/pryon
adb shell setprop ctl.restart pryond
```

If `adb root` is refused, allow it first with `adb shell echo_service adb root on`.

## 3. Choose it

1. Restart the display once: `adb reboot`.
2. In Kiosk Satellite, open **Voice Satellite > Wake Word** and set **Wake word engine** to **Amazon**. Home Assistant has the same choice, as **VS Wake word engine**.
3. Choose the **Wake word language** and the wake word.

It needs Kiosk Satellite 2026.11.14 or newer. Saying "stop" also works: it ends a ringing timer or a reply.

## Checking it

```bash
adb shell pryond status
```

| In the answer | Meaning |
|---|---|
| `"available":true` | The engine works |
| `missing` | Libraries that are not in `lib` |
| `models` | What was found, with its wake words |
| `skipped` | Models it cannot use, and why |

If **Amazon** does not show up in Kiosk Satellite, restart the display. Kiosk Satellite only looks when it starts.

## Good to know

- System updates and `lenlin repartition` keep the files. A factory reset or a new installation erases them.
- `pryond` never changes your files. It works from its own copies in `/data/pryond`.
- To remove the engine, run `adb root`, then `adb shell "rm -r /data/pryon/*"`, and restart the display.
