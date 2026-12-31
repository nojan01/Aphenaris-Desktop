#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -f "$tmp/stars" "$tmp/sky.png"; rmdir "$tmp"' EXIT
gcc -O2 Quellen/stars.c -lpng -lm -o "$tmp/stars"
sizes=(1920x1080 2560x1440 3840x2160 1920x1200 2560x1600 3440x1440 1366x768 1280x1024 1600x1200 5120x1440)
if (($#)); then sizes=("$@"); fi
for size in "${sizes[@]}"; do
 [[ $size =~ ^[1-9][0-9]{2,4}x[1-9][0-9]{2,4}$ ]] || exit 1
 w=${size%x*}; h=${size#*x}
 (( w<=16384 && h<=16384 )) || exit 1
 mkdir -p "$size"
 for name in Orbital Eclipse Polarnacht Aurora Deep-Space Nebula-V2; do
  out="$size/$name-$size.png"
  [[ ! -e "$out" ]] || continue
  anchor=50; mode=-1
  case $name in
   Orbital) anchor=88; mode=3;;
   Nebula-V2) anchor=32; mode=0;;
   Deep-Space) anchor=60; mode=1;;
   Aurora) mode=2;;
   Eclipse) anchor=57;;
   Polarnacht) anchor=57;;
  esac
  W=$(((h*1939+405)/811)); H=$h
  if ((W<w)); then W=$w; H=$(((w*811+969)/1939)); fi
  X=$(((W-w)*anchor/100))
  vf="format=gbrp,scale=$W:$H:flags=lanczos,crop=$w:$h:$X:(ih-oh)/2,setsar=1"
  if [[ $name == Orbital ]] && (( H>h )); then vf="format=gbrp,scale=$W:$H:flags=lanczos,crop=$w:$h:$X:(ih-oh)*0.28,setsar=1"; fi
  if [[ $name == Eclipse ]] && (( H*4>h*5 )); then vf="format=gbrp,scale=-1:$h:flags=lanczos,pad=$w:$h:(ow-iw)/2:0:black,setsar=1"; fi
  args=(-i "Quellen/$name.png")
  if ((mode>=0)) && ((mode!=3 || H==h)); then
   "$tmp/stars" "$w" "$h" "$mode" "$X" > "$tmp/sky.png"
   args+=(-i "$tmp/sky.png" -filter_complex "[0]${vf}[base];[1]format=gbrp[stars];[base][stars]blend=all_mode=screen,format=rgb24")
  else
   args+=(-vf "$vf,format=rgb24")
  fi
  ffmpeg -v error -n "${args[@]}" -frames:v 1 "$out"
 done
done
