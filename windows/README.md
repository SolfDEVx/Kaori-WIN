# Kaori on Windows

Kaori is a GTK4 + libadwaita (PyGObject) app. On Windows it runs through
MSYS2's MINGW64 toolchain and is frozen with PyInstaller, the same approach
used for macOS (`mac/`).

## What changed in the Python code

- `src/passwords.py`: saves/loads/deletes passwords in the **Windows
  Credential Manager** (ctypes + advapi32, no extra dependency).
- `src/server.py`: looks for `java.exe`, starts the JVM without a console
  window and with a valid stdin.
- Everything Linux-only (tray via DBus, background mode, autostart) was
  already gated with `sys.platform == 'linux'`, so it is simply hidden on
  Windows.

## Before building: get the REAL Suwayomi jar

`src/Suwayomi-Server-v2.4.2366.jar` is a Git LFS pointer (about 130 bytes)
when you download the repo as a ZIP. You need the real file (about 183 MB):

    git lfs install
    git clone https://github.com/riyaniii/Kaori.git
    # or, in an existing clone:  git lfs pull

## Option A: GitHub Actions (no Windows setup needed)

1. Put this code in your own GitHub repo (a fork of Kaori works; keep Git LFS).
2. Open the **Actions** tab, choose **Windows**, press **Run workflow**.
3. Download the `Kaori-Windows-x64` artifact: installer (`-setup.exe`)
   and portable `.zip`.

## Option B: build locally

1. Install MSYS2 and open the **MSYS2 MINGW64** shell.
2. Install the packages listed at the top of `windows/build.sh`.
3. From the repo root: `./windows/build.sh`
4. Result: `dist/Kaori/Kaori.exe`. For an installer, install Inno Setup and run
   `iscc /DAppVersion=1.0.0 windows\kaori.iss`.

## Logs

- App log: `%LOCALAPPDATA%\kaori\kaori.log`
- Server log: `%LOCALAPPDATA%\kaori\server.log` (GLib's user cache dir)
