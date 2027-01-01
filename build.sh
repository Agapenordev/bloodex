#!/bin/sh
set -eu
cd "$(dirname "$0")"
fetched=$(mktemp -d)
trap 'rm -rf "$fetched"' EXIT
export BLOOD_CPU=generic
python3 registry/catalog.py > "$fetched/index.json"
blood check
blood lint
blood test
mkdir -p target/release
blood build --release -o target/release/bloodex
set --
while read -r sha file url; do
    icon="assets/icons/$file"
    if [ ! -f "$icon" ]; then
        curl -qfsSL --proto '=https' --max-time 30 --max-filesize 1048576 "$url" -o "$fetched/$file"
        icon="$fetched/$file"
    fi
    printf '%s  %s\n' "$sha" "$icon" | sha256sum --check --status
    # Blood's SVG renderer has no radial gradients, blur or stylesheets. These icons ship as pictures.
    if [ -f "assets/icons/rendered/${file%.*}.png" ]; then icon="assets/icons/rendered/${file%.*}.png"; fi
    set -- "$@" --add-section ".bloodbank.icon.${file%.*}=$icon"
done < assets/icons/sources.txt
for icon in assets/icons/custom/*.png; do
    [ -f "$icon" ] || continue
    name=${icon##*/}
    set -- "$@" --add-section ".bloodbank.icon.${name%.png}=$icon"
done
for file in assets/previews/*.png assets/previews/*.jpg; do
    name=${file##*/}
    set -- "$@" --add-section ".bloodbank.preview.${name%.*}=$file"
done
for file in assets/thumbs/*.jpg; do
    name=${file##*/}
    set -- "$@" --add-section ".bloodbank.thumb.${name%.*}=$file"
done
objcopy "$@" --add-section ".bloodbank.registry=$fetched/index.json" --add-section .bloodbank.icon_notices=assets/icons/NOTICES.txt \
    --add-section .bloodbank.github=assets/github.json --add-section .bloodbank.details=assets/details.json --add-section .bloodbank.serum_license=assets/SerumUI-LICENSE.txt \
    --add-section .bloodbank.mono=assets/fonts/OpenMono.ttf \
    --add-section .bloodbank.regular=assets/fonts/Inter-Regular.ttf --add-section .bloodbank.medium=assets/fonts/Inter-Medium.ttf \
    --add-section .bloodbank.semibold=assets/fonts/Inter-SemiBold.ttf --add-section .bloodbank.display=assets/fonts/Inter-Display.ttf \
    --add-section .bloodbank.mono_license=assets/fonts/OpenMono-OFL.txt \
    --add-section .bloodbank.display_license=assets/OFL.txt target/release/bloodex
