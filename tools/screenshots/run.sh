#!/usr/bin/env bash
# Screenshots of every page of the screens, rendered on this machine without the boards.
#
#   tools/screenshots/run.sh [7in|10in|4in|all]    (default: all)
#
# Builds an ESPHome host program per screen (gen_host.py) with the real UI, offline and theme
# packages, runs it headless, and leaves docs/screenshots/<board>/<page>.png, the images the
# README shows: run it after every change to the screens and commit the images with it.
# Needs SDL2 (sdl2-config) and a C++ compiler; fonts are downloaded on the first build.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
cd "$repo"

case "${1:-all}" in
  all) boards=(7in 10in 4in) ;;
  7in|10in|4in) boards=("$1") ;;
  *) echo "usage: $0 [7in|10in|4in|all]" >&2; exit 2 ;;
esac

py="$(mise where pipx:esphome)/esphome/bin/python"

for board in "${boards[@]}"; do
  build="$here/build/$board"
  shots="$build/shots"
  out="$repo/docs/screenshots/$board"
  echo "== $board"
  config="$("$py" "$here/gen_host.py" "$board" "$build")"
  mise exec -- esphome compile "$config"
  bin="$(find "$build/.esphome/build" -path '*/.pioenvs/*/program' -type f -newer "$config" | head -n 1)"
  [ -z "$bin" ] && bin="$(find "$build/.esphome/build" -path '*/.pioenvs/*/program' -type f | head -n 1)"
  if [ -z "$bin" ]; then
    echo "no host program found under $build/.esphome/build" >&2
    exit 1
  fi
  rm -rf "$shots" "$build/prefs"
  mkdir -p "$shots" "$build/prefs"
  # Fresh preferences each run, so the theme starts from its default colour.
  ESPHOME_SNAPSHOT_DIR="$shots" ESPHOME_PREFDIR="$build/prefs" SDL_VIDEODRIVER=dummy \
    timeout 120 "$bin" | tee "$build/run.log" | grep -E 'shots|snapshot|\[E\]|\[W\]' || true
  rm -rf "$out"
  mkdir -p "$out"
  "$py" "$here/to_png.py" "$shots" "$out" "$build/pages.txt"
done
