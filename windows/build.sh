#!/usr/bin/env bash
# Build Kaori for Windows. Run from an MSYS2 *MINGW64* shell, in the repo root.
#
# One-time setup (MSYS2 MINGW64 shell):
#   pacman -S --needed mingw-w64-x86_64-{gtk4,libadwaita,python,python-pip,python-gobject,\
#     blueprint-compiler,meson,ninja,gettext-tools,pkgconf,librsvg,adwaita-icon-theme,\
#     gsettings-desktop-schemas,gobject-introspection,python-pillow,python-pyinstaller,\
#     python-babel,python-httpx,python-aiohttp,webp-pixbuf-loader} unzip curl
#   pip install --break-system-packages diskcache "gql[aiohttp,websockets,httpx]"
#
# You also need the REAL Suwayomi jar in src/ (see windows/README.md).
set -euo pipefail

JRE_ZULU_BUILD="${JRE_ZULU_BUILD:-25.36.205}"
JRE_ZULU_JAVA="${JRE_ZULU_JAVA:-25.0.4.1}"
ROOT="$(pwd)"

jar=$(ls src/Suwayomi-Server-*.jar)
if [ "$(stat -c %s "$jar")" -lt 1000000 ]; then
  echo "ERROR: $jar is a Git LFS pointer, not the real jar" >&2
  exit 1
fi

echo "== Resources (blueprints, gresource) =="
rm -rf build
meson setup build
meson compile -C build
GRESOURCE=$(find build -name kaori.gresource | head -1)
test -n "$GRESOURCE"
export KAORI_GRESOURCE="$ROOT/$GRESOURCE"

echo "== Schemas, locales, version =="
VERSION=$(sed -n "s/^[[:space:]]*version:[[:space:]]*'\([^']*\)'.*/\1/p" meson.build | head -1)
mkdir -p build/schemas build/locale
cp data/io.github.riyaniii.Kaori.gschema.xml build/schemas/
glib-compile-schemas build/schemas
for po in po/*.po; do
  [ -e "$po" ] || continue
  lang=$(basename "$po" .po)
  mkdir -p "build/locale/$lang/LC_MESSAGES"
  msgfmt -o "build/locale/$lang/LC_MESSAGES/kaori.mo" "$po"
done
echo "$VERSION" > build/version

echo "== JRE and icon =="
JRE_ZIP="zulu${JRE_ZULU_BUILD}-ca-jre${JRE_ZULU_JAVA}-win_x64.zip"
if [ ! -d build/jre ]; then
  curl -fsSL "https://cdn.azul.com/zulu/bin/${JRE_ZIP}" -o "build/${JRE_ZIP}"
  mkdir -p build/jre
  unzip -q "build/${JRE_ZIP}" -d build/jre
fi
JRE_HOME=$(dirname "$(dirname "$(find build/jre -name java.exe | head -1)")")
"$JRE_HOME/bin/java.exe" -version

rsvg-convert -w 256 -h 256 \
  data/icons/hicolor/scalable/apps/io.github.riyaniii.Kaori.svg -o build/icon.png
python -c "from PIL import Image; Image.open('build/icon.png').save('build/Kaori.ico', sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])"
export KAORI_ICON="$ROOT/build/Kaori.ico"

echo "== PyInstaller =="
rm -rf build/pypkg dist
mkdir -p build/pypkg
cp -r src build/pypkg/kaori
export KAORI_ROOT="$ROOT"
python -m PyInstaller --clean --noconfirm \
  --workpath build/pyinstaller --distpath dist windows/kaori.spec
rm -rf build/pypkg

for tl in Gtk-4.0.typelib Adw-1.typelib; do
  find dist/Kaori -iname "$tl" | grep -q . || { echo "ERROR: $tl missing from the bundle" >&2; exit 1; }
done
test -f dist/Kaori/_internal/Suwayomi-Server.jar

mkdir -p dist/Kaori/_internal/runtime
cp -r "$JRE_HOME"/. dist/Kaori/_internal/runtime/
dist/Kaori/_internal/runtime/bin/java.exe -version

echo "== Done: dist/Kaori/Kaori.exe (version $VERSION) =="
echo "Installer: iscc /DAppVersion=$VERSION windows\\kaori.iss"
