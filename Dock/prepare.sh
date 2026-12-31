#!/bin/bash
set -eu
cd "$(dirname "$0")"
target=${1:?Zielverzeichnis fehlt}
mkdir -p "$target/icons"
cp -r src/. "$target/"
while IFS= read -r icon; do
    cp "../assets/icons/$icon" "$target/icons/"
done < ../Installer/public-icons.txt
cp ../Voyager/folder.svg "$target/icons/vel-folder.svg"
glib-compile-schemas --strict "$target/schemas"
