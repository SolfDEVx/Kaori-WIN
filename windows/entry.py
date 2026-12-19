"""PyInstaller entry point for the Windows build.

Windows counterpart of mac/entry.py. It:

  1. sends stdout/stderr to a log file (a windowed .exe has no console, and
     sys.stdout/sys.stderr are None there),
  2. points GI_TYPELIB_PATH at the bundled typelibs,
  3. points JAVA_HOME/PATH at the bundled Azul Zulu JRE,
  4. points GSETTINGS_SCHEMA_DIR at the bundled schema,
  5. registers the bundled gresource and hands off to kaori.main.

Layout inside the frozen bundle (PyInstaller 6 onedir):

  Kaori.exe
  _internal\\                         <- sys._MEIPASS
    share\\kaori\\kaori.gresource
    share\\kaori\\version
    share\\glib-2.0\\schemas\\
    share\\locale\\<lang>\\LC_MESSAGES\\kaori.mo
    girepository-1.0\\*.typelib
    runtime\\bin\\java.exe             <- not named "jre" (breaks Suwayomi's
                                         GraphQL class scanning)
    Suwayomi-Server.jar
"""

import gettext
import locale
import os
import signal
import sys


def frozen_base() -> str:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def prepend_env(name: str, value: str) -> None:
    existing = os.environ.get(name, "")
    os.environ[name] = value + (os.pathsep + existing if existing else "")


def redirect_console() -> None:
    if sys.stdout is not None and sys.stderr is not None:
        return
    root = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    log_dir = os.path.join(root, "kaori")
    os.makedirs(log_dir, exist_ok=True)
    log = open(os.path.join(log_dir, "kaori.log"), "a",
               encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = log
    if sys.stderr is None:
        sys.stderr = log


redirect_console()

typelib_dir = os.path.join(frozen_base(), "girepository-1.0")
if os.path.isdir(typelib_dir):
    prepend_env("GI_TYPELIB_PATH", typelib_dir)

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gio

APPLICATION_ID = "io.github.riyaniii.Kaori"


def read_version(pkgdatadir: str) -> str:
    try:
        with open(os.path.join(pkgdatadir, "version"), encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def main() -> int:
    base = frozen_base()
    pkgdatadir = os.path.join(base, "share", "kaori")
    localedir = os.path.join(base, "share", "locale")
    schemadir = os.path.join(base, "share", "glib-2.0", "schemas")
    jre_bin = os.path.join(base, "runtime", "bin")

    if os.path.isdir(jre_bin):
        os.environ["JAVA_HOME"] = os.path.dirname(jre_bin)
        prepend_env("PATH", jre_bin)

    if os.path.isdir(schemadir):
        os.environ["GSETTINGS_SCHEMA_DIR"] = schemadir

    # Pick the UI language from the Windows locale when LANG isn't set.
    if not os.environ.get("LANGUAGE") and not os.environ.get("LANG"):
        try:
            lang = locale.getdefaultlocale()[0]
            if lang:
                os.environ["LANGUAGE"] = lang
        except Exception:
            pass

    sys.path.insert(1, pkgdatadir)
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    if hasattr(locale, "bindtextdomain"):
        locale.bindtextdomain("kaori", localedir)
        locale.textdomain("kaori")

    try:
        gettext.bindtextdomain("kaori", localedir)
        gettext.textdomain("kaori")
    except AttributeError:
        print("Translations unavailable.", file=sys.stderr)

    resource = Gio.Resource.load(os.path.join(pkgdatadir, "kaori.gresource"))
    Gio.resources_register(resource)

    from kaori import main as kaori_main

    return kaori_main.main(read_version(pkgdatadir))


if __name__ == "__main__":
    sys.exit(main())
