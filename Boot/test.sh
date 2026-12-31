#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
dpkg-deb -R aphenaris-boot_1.0.11_all.deb "$tmp/pkg"
cp "$tmp/pkg/DEBIAN/postinst" "$tmp/script"
cmp postinst "$tmp/script"
for f in /var/backups /etc/default /etc/plymouth /usr/share /boot; do sed -i "s|$f|$tmp/pkg$f|g" "$tmp/script"; done
cd "$tmp/pkg"
mkdir -p etc/plymouth etc/default/grub.d boot/grub
echo old > boot/grub/grub.cfg
echo old > "boot/initrd.img-$(uname -r)"
echo old > etc/plymouth/plymouthd.conf
echo old > etc/default/grub
sed -i 's|^#!/bin/sh|#!/bin/sh|' "$tmp/script"
export ROOT="$PWD"
cat > "$tmp/mocks" <<'MOCK'
plymouth-set-default-theme() { echo aphenaris >"$ROOT/etc/plymouth/plymouthd.conf"; echo aphenaris; }
update-initramfs() { echo new > "$ROOT/boot/initrd.img-$(uname -r)"; }
lsinitramfs() { echo init; find usr/share/plymouth -type f; }
update-grub() { printf '# aphenaris-debug-test\nset theme=aphenaris-boot/grub/theme.txt\nlinux /vmlinuz-%s quiet splash\ninitrd /initrd.img-%s\n' "$(uname -r)" "$(uname -r)" > "$ROOT/boot/grub/grub.cfg"; }
grub-script-check() { if [ "$FAIL" = yes ]; then return 1; fi; /usr/bin/grub-script-check "$1"; }
MOCK
cat "$tmp/mocks" "$tmp/script" >"$tmp/test"
if FAIL=yes bash "$tmp/test" configure; then exit 1; fi
for f in etc/plymouth/plymouthd.conf boot/grub/grub.cfg "boot/initrd.img-$(uname -r)";do grep -qx old "$f"; done
test ! -e etc/default/grub.d/91-aphenaris.cfg
FAIL=no bash "$tmp/test" configure
grep -qx new "boot/initrd.img-$(uname -r)"
echo OK
cp boot/grub/grub.cfg "$tmp/before"
echo old-menu >>boot/grub/grub.cfg
if FAIL=yes bash "$tmp/test" configure 1.0.4; then exit 1; fi
grep -qx old-menu boot/grub/grub.cfg
FAIL=no bash "$tmp/test" configure 1.0.4
cmp "$tmp/before" boot/grub/grub.cfg
echo 'Upgrade and rollback OK'
