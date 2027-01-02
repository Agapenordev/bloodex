#!/bin/sh
set -eu
cd "$(dirname "$0")"
fetched=$(mktemp -d)
trap 'rm -rf "$fetched"' EXIT
export BLOOD_CPU=generic PYTHONUTF8=1
python=$(command -v python3 || command -v python)
program=target/release/bloodex
case $(uname -s) in MINGW*|MSYS*|CYGWIN*) program=$program.exe; windows=1 ;; *) windows= ;; esac
# The tests and a development build read the list from here.
"$python" registry/catalog.py > assets/catalog.json
sed -n 's/^ *version: "\(.*\)".*/\1/p' package.blood > "$fetched/version"
blood check
blood lint
blood test
mkdir -p target/release
if [ "$windows" ]; then
    # Blood links to vcruntime140.dll, which a fresh Windows lacks. The linker reads this and builds that part in.
    export LINK="libcmt.lib libvcruntime.lib /NODEFAULTLIB:libucrt.lib"
fi
blood build --release -o "$program"

# Everything that travels inside the program, as "key=file".
set --
while read -r sha file url; do
    icon="assets/icons/$file"
    if [ -f "registry/icons/${file%.*}.png" ]; then continue; fi
    if [ ! -f "$icon" ]; then
        curl -qfsSL --proto '=https' --max-time 30 --max-filesize 1048576 "$url" -o "$fetched/$file"
        icon="$fetched/$file"
    fi
    printf '%s  %s\n' "$sha" "$icon" | sha256sum --check --status
    # Blood's SVG renderer has no radial gradients, blur or stylesheets. These icons ship as pictures.
    if [ -f "assets/icons/rendered/${file%.*}.png" ]; then icon="assets/icons/rendered/${file%.*}.png"; fi
    set -- "$@" "icon.${file%.*}=$icon"
done < assets/icons/sources.txt
for file in assets/previews/*.png assets/previews/*.jpg; do
    name=${file##*/}
    set -- "$@" "preview.${name%.*}=$file"
done
for file in assets/thumbs/*.jpg; do
    name=${file##*/}
    set -- "$@" "thumb.${name%.*}=$file"
done
for file in registry/icons/*.png; do
    name=${file##*/}
    set -- "$@" "icon.${name%.*}=$file"
done
set -- "$@" "registry=assets/catalog.json" "version=$fetched/version" icon_notices=assets/icons/NOTICES.txt \
    serum_license=assets/SerumUI-LICENSE.txt \
    regular=assets/fonts/Inter-Regular.ttf medium=assets/fonts/Inter-Medium.ttf semibold=assets/fonts/Inter-SemiBold.ttf \
    display=assets/fonts/Inter-Display.ttf display_license=assets/OFL.txt \
    mono=assets/fonts/OpenMono.ttf mono_license=assets/fonts/OpenMono-OFL.txt

if [ "$windows" ]; then
    "$python" tools/pack.py "$program" "$@"
else
    for entry in "$@"; do
        set -- "$@" --add-section ".bloodbank.$entry"
        shift
    done
    objcopy "$@" "$program"
fi
