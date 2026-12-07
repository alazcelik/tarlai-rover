# tarlAI app

The app you use to run the rover and look at your plants. It comes in two versions that share the same code:

| Version | Runs on | What it's for | File |
|---|---|---|---|
| **Phone app** | Android 8.0 or newer | Start a mission, watch the camera live, see the field map, look at photos, read the soil | `dist/tarlAI.apk` |
| **Studio** | Any computer with Chrome, Edge or Firefox | Look through all missions on a big screen: photos, trends over time, reports | `dist/tarlAI-Studio.html` |

Both have a **demo mode** with a pretend rover, so you can try everything before the real rover is ready.

## Install the phone app (Android)

1. Copy `dist/tarlAI.apk` to the phone (USB cable, Google Drive, Telegram to yourself, anything works).
2. On the phone, tap the file in the Files app.
3. Android will say it can't install apps from this source. Tap **Settings** and switch on
   **Allow from this source** (on some phones: Settings -> Security -> Install unknown apps). Go back and tap **Install**.
4. If Play Protect warns about an "unknown developer": tap **More details -> Install anyway**. That warning is normal
   for any app that doesn't come from the Play Store.

Updating later: install the new APK over the old one. Your missions and settings stay.
(If Android says "App not installed" during an update, the new APK was signed on a different computer. Uninstall the
old app first; that deletes the saved demo missions.)

With a USB cable and developer mode on, this also works: `adb install -r dist/tarlAI.apk`

## Open Studio (computer)

Double-click `dist/tarlAI-Studio.html`. That's it: no internet, no server, no install. Everything (fonts, pictures,
code) is packed inside that one file, so you can also put it on a USB stick or e-mail it.

There is also `dist/tarlAI-phone.html`: the phone app as one file, so you can try it in a computer browser
(press F12 -> phone icon in Chrome to see it at phone size).

## Demo rover vs real rover

The app starts in **demo mode**. The demo rover drives around a made-up field, takes "photos", reads made-up soil
values, and its battery runs down. Nothing is sent anywhere. Good for learning the app and for showing it to people.

To use the **real rover**:

1. On the Raspberry Pi, the rover program must be running: `rover/main.py` (it starts by itself at boot if you
   installed `rover/tarlai.service`, see `rover/README.md`).
2. The phone must be on the **same Wi-Fi** as the rover.
3. In the app: **Settings -> Rover -> Real rover**, and type the rover's address, for example `192.168.1.42:8000`
   (your home Wi-Fi) or `192.168.4.1:8000` (if the Pi makes its own hotspot). Port 8000 is what `rover/main.py`
   uses. To find the Pi's address: run `hostname -I` on the Pi, or look at your router's list of devices.
   `tarlai.local:8000` may work too, but many Android phones don't understand `.local` names, so the number is safer.

What works with the real rover today: the live camera, moving the camera head, reading the soil, taking photos and
fetching them into the app.

What does **not** work yet: **missions** (the rover driving the field by itself and stopping to take photos).
For that the rover needs a GPS module and "autonomy" code (follow the rows, stop, come back), and the rover code
doesn't have those yet. Until then the Start mission button explains this, and missions only run in demo mode.
Photos fetched from the real rover have no map position, so they show "No map for these photos".

## Rebuild the app after changing the code

All the screens are plain HTML, CSS and JavaScript in `web/`. Edit those, then rebuild.

**Quick check without building:** open the page in a browser through a tiny web server:

```bash
cd app/web
python3 -m http.server 8080
# then open http://localhost:8080/index.html  (phone)  or  http://localhost:8080/studio.html  (Studio)
```

**Option A: `build.sh` (Linux / macOS / WSL on Windows)**

```bash
cd app
ANDROID_HOME=~/Android/Sdk ./build.sh     # APK + both HTML files, takes about 10 seconds
./build.sh html                           # only the HTML files, needs nothing but Python 3
```

You need Python 3, Java (JDK 17 or newer) and the Android SDK with *Android 14 (API 34) SDK Platform* and
*Build-Tools 34.0.0* (install them in Android Studio -> SDK Manager, or with `sdkmanager "platforms;android-34" "build-tools;34.0.0"`).
`build.sh` uses the SDK tools directly, without Gradle, so it downloads nothing.

The first time, it creates the standard Android debug signing key in `~/.android/debug.keystore` (your home folder,
not the project, so it never ends up in git). Keep that file if you want updates to install over the old app.

**Option B: Android Studio**

Open the `app/android` folder in Android Studio and press Run. It copies `web/` into the app by itself before every
build. The first time, Gradle downloads a lot (a few hundred MB), so use a good internet connection.

## Folders

```
app/
  web/              the app itself: HTML, CSS, JavaScript (EDIT HERE)
    index.html      phone app          studio.html   Studio (computer)
    css/  js/       styles and code    (js/screens/ = one file per phone screen, js/studio-*.js = Studio views)
    assets/         fonts, logo, rover picture, demo photos
  android/          small Android project: one screen that shows web/ in a WebView (MainActivity.java)
  tools/bundle.py   packs a page and everything it uses into one .html file
  build.sh          builds everything into dist/
  web-build/        temporary copy of web/ without test files (made by build.sh, not in git)
  dist/             finished APK and HTML files (made by build.sh, not in git)
```

## Notes

- The demo photos in `web/assets/photos/` are free stock pictures from Unsplash, used as placeholders until the
  rover takes its own. The leaf health check works on them the same way it will on real photos.
- Saved missions and settings live in the app's own storage on the phone (and in the browser for Studio).
  Uninstalling the app or clearing browser data deletes them.
- The app talks to the rover over plain `http` on your own Wi-Fi. There is no password on the rover, so only use
  it on a network you trust (see the security note in `rover/main.py`).
