# SkillKraft Drive for Android (practice app)
The app for Appium practice. It talks to the Drive server on your own laptop.

## Build and install
1. Install Android Studio with an emulator running Android 11 or newer, and a JDK 17 or newer.
2. Set `ANDROID_HOME` to your Android SDK folder.
3. Start the server (see the folder above), then: `sh build.sh`
4. `adb install -r build/skillkraft-drive.apk`

The server address is filled in as `http://10.0.2.2:8000`, which is your laptop as seen from the emulator.

## Finding controls
Package `dev.skillkraft.cloud`, activity `.MainActivity`. Resource ids are `dev.skillkraft.cloud:id/<name>`.

| Screen | Ids |
|---|---|
| Sign in, register, reset | `server`, `email`, `nickname`, `password`, `captcha`, `code`, `new_code`, `submit`, `show_register`, `show_reset` |
| Signed in | `title`, `who`, `who_email`, `menu`, `list`, `row_name`, `row_more` |
| My Files | `path`, `up`, `new_folder`, `upload`, `search`, `search_go` |
| Dialogs | `input`, and for a share `code`, `access`, `check`, `found`, `save` |

- `menu` opens a list of places: tap an entry by its text.
- The row menu button has the accessibility label `More <name>`.
- Dialog buttons are Android's own: `android:id/button1` for OK or Close and `android:id/button2` for Cancel. Their text may show in capitals.
- The server's messages appear as toasts, for example "Registered successfully".
- The administrator is `admin@drive.test` with password `admin-pass-1`.
