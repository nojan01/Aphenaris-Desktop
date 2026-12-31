#!/bin/sh
# Use an existing release identity. Never generate or export a secret key here.
set -eu
[ "$#" -eq 2 ] || { echo 'Usage: sign-release.sh FILE.deb FULL_FINGERPRINT' >&2; exit 2; }
package=$(realpath -- "$1")
fingerprint=$2
case "$fingerprint" in *[!A-Fa-f0-9]*) exit 2;; esac
[ "${#fingerprint}" -eq 40 ] || [ "${#fingerprint}" -eq 64 ] || exit 2
[ "$(dpkg-deb -f "$package" Package)" = aphenaris-installer ]
[ ! -e "$package.asc" ] || { echo 'Signature already exists.' >&2; exit 1; }
gpg --local-user "$fingerprint" --armor --output "$package.asc" --detach-sign "$package"
gpg --verify "$package.asc" "$package"
