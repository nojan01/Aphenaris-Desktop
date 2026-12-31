#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp theme.txt "$tmp/theme.txt"
sed "s|/boot/grub/grub.cfg|$tmp/grub.cfg|g;s|/usr/share/aphenaris-boot/grub/theme.txt|$tmp/theme.txt|g" width.py >"$tmp/width.py"
sed "s|/usr/share/aphenaris-boot|$tmp|g" 99_aphenaris >"$tmp/hook"
printf "set theme=%s/theme.txt\nmenuentry 'Debian GNU/Linux' {\n true\n}\nsubmenu 'Advanced options for Debian GNU/Linux' {\n menuentry 'Long kernel recovery entry in a submenu' {\n true\n }\n}\nmenuentry 'UEFI Firmware Settings' {\n true\n}\n" "$tmp" >"$tmp/base"
for x in 380 532 380;do
 cp "$tmp/base" "$tmp/grub.cfg.new"
 if [ "$x" = 532 ]; then printf "menuentry 'Ein weiteres Betriebssystem auf einer zweiten Festplatte' {\n true\n}\n" >> "$tmp/grub.cfg.new";fi
 sh "$tmp/hook" >>"$tmp/grub.cfg.new"
 grub-script-check "$tmp/grub.cfg.new"
 grep -qx "  width = $x" "$tmp/theme.txt"
done
