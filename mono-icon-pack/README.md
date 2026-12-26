# Mono

A white-on-black icon pack for Android 8.0 and newer, with five matching wallpapers.
It works in launchers that support icon packs, such as Nova and Lawnchair.

## Install

1. Copy `Mono.apk` to the phone and open it. Allow installs from that app if Android asks.
2. Apply it:
   - **Nova:** open Mono and tap **Apply in Nova**, or go to Nova Settings › Look & feel › Icon style › Icon theme.
   - **Lawnchair:** Home settings › General › Icon pack › Mono.
3. Open Mono and tap a wallpaper to set it.

## Build

`./build.sh` writes `build/Mono.apk`. It needs Ubuntu; on Windows, run it inside WSL.
The packages to install are listed at the top of the script.

The first build creates `mono.keystore`, which git ignores. Keep a copy: Android only
installs an update over the old version if both were signed with the same key.

| Path | What it does |
|---|---|
| `tools/convert_icons.py` | Turns the Lawnicons SVGs into white-on-black Android icons and writes the app list |
| `tools/make_wallpapers.py` | Draws the wallpapers |
| `app/java` | The app: shows your apps, applies the pack in Nova, sets wallpapers |

## Credits

The icon line art and the app list come from
[Lawnicons](https://github.com/LawnchairLauncher/lawnicons), used under the Apache License 2.0
(see `LICENSE-lawnicons.txt`) and recolored to white on black. App logos belong to their owners.
