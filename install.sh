#!/bin/bash
# Viral Shorts Studio: installer for macOS.
#   bash install.sh            show what is missing, ask once, install it
#   bash install.sh --check    only look, change nothing
#   bash install.sh --yes      install without asking
# Everything goes into the .tools folder next to this file. The only thing outside it: one small text file for each AI assistant
# on this Mac, so it can find the studio in any chat. No password, no Homebrew, and it is safe to run again.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; T="$HERE/.tools"; MODE=ask
for a in "$@"; do case "$a" in --check) MODE=check;; --yes) MODE=yes;; *) echo "Unknown option $a. Use --check or --yes."; exit 2;; esac; done
[ "$(uname)" = "Darwin" ] || { echo "This installer is for Macs. On Windows, run install.ps1."; exit 1; }
[ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ] || { echo "Viral Shorts Studio needs a Mac with an Apple chip (M1 or newer). This one has an Intel chip. Nothing was installed."; exit 1; }

PY="$T/venv/bin/python"; UV="$T/uv/uv"
export UV_PYTHON_INSTALL_DIR="$T/python" UV_CACHE_DIR="$T/cache"
KOKORO="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
size() { stat -f %z "$1" 2>/dev/null || echo 0; }
BLENDER="https://mirror.clarkson.edu/blender/release/Blender5.2/blender-5.2.3-macos-arm64.dmg"        # official mirrors, checked by checksum
BLENDER2="https://mirrors.dotsrc.org/blender/release/Blender5.2/blender-5.2.3-macos-arm64.dmg"
BLENDER_SIZE=346295881; BLENDER_SHA=acc05374485a272342d4b323c15ac01953e7f697da2f1bad8af9c3bf087267a4
packages_ok() { [ -x "$PY" ] && cmp -s "$HERE/requirements.txt" "$T/installed.txt"; }
voice_ok() { [ "$(size "$T/kokoro-v1.0.onnx")" = 325532387 ] && [ "$(size "$T/voices-v1.0.bin")" = 28214398 ]; }
words_ok() { [ -f "$T/whisper.ok" ] && [ -n "$(find -L "$T/whisper" -name model.bin 2>/dev/null)" ]; }
links_ok() { [ -x "$T/venv/bin/yt-dlp" ]; }
blender_ok() {
  for b in "${VSS_BLENDER:-}" "$T/Blender.app/Contents/MacOS/Blender" "/Applications/Blender.app/Contents/MacOS/Blender" "$HOME/Applications/Blender.app/Contents/MacOS/Blender" "$(command -v blender)"; do
    [ -n "$b" ] && [ -x "$b" ] || continue
    v="$("$b" --version 2>/dev/null | sed -n 's/^Blender \([0-9]*\)\..*/\1/p' | head -1)"
    [ "${v:-0}" -ge 5 ] && return 0
  done; return 1; }

next() {  # what is still missing, if anything
  (cd "$HERE" && "$PY" -m vss connect)
  echo; echo "READY${1:+, except: $1}. The studio is in $HERE"
  echo "Assistant: the person is waiting for you. Read $HERE/docs/START.md from step 1, and ask in this same chat: What do you want to build?"
  echo "           They don't have to open a folder or type a command.${1:+ Tell them in one sentence what is missing.}"
  echo "Person:    tell your AI assistant what you want to build."; }

echo; echo "Viral Shorts Studio"; echo
missing=0
line() { if $2; then echo "  ready    $1"; else echo "  missing  $1  ($3)"; missing=$((missing+1)); fi; }
line "Python and its packages" packages_ok "about 600 MB"
line "The free narrator voice, Kokoro" voice_ok "354 MB"
line "Word timing, Whisper" words_ok "about 480 MB"
line "Reading channels, yt-dlp" links_ok "about 120 MB"
line "Blender 5, only for the blocky 3D look" blender_ok "346 MB, 1 GB on disk"
echo
[ "$missing" = 0 ] && { echo "Everything is installed."; [ "$MODE" = check ] || next; exit 0; }
[ "$MODE" = check ] && exit 1
if [ "$MODE" = ask ]; then
  printf "Install what is missing? It is all free. (y/n) "; read -r a; case "$a" in y|Y|yes|Yes) ;; *) echo "Nothing was changed."; exit 0;; esac
fi
mkdir -p "$T"; failed=()
get() {  # address, file, exact size: a broken download is picked up where it stopped
  [ "$(size "$2")" = "$3" ] && return 0
  curl -L --fail --retry 3 -C - --progress-bar -o "$2.part" "$1" || return 1
  [ "$(size "$2.part")" = "$3" ] || { echo "The download of $(basename "$2") came out the wrong size."; return 1; }
  mv "$2.part" "$2"; }

if ! packages_ok; then
  echo; echo "Python and its packages"
  { [ -x "$UV" ] || curl -LsSf https://astral.sh/uv/install.sh | env UV_UNMANAGED_INSTALL="$T/uv" sh; } \
    && { [ -x "$PY" ] || "$UV" venv --python 3.12 "$T/venv"; } \
    && "$UV" pip install --python "$PY" -r "$HERE/requirements.txt" \
    && cp "$HERE/requirements.txt" "$T/installed.txt" || failed+=("Python and its packages")
fi
if ! voice_ok; then
  echo; echo "The narrator voice"
  get "$KOKORO/voices-v1.0.bin" "$T/voices-v1.0.bin" 28214398 && get "$KOKORO/kokoro-v1.0.onnx" "$T/kokoro-v1.0.onnx" 325532387 || failed+=("The narrator voice")
fi
if ! words_ok && packages_ok; then
  echo; echo "Word timing"
  "$PY" -c "import sys; from faster_whisper import WhisperModel; WhisperModel('small.en', device='cpu', compute_type='int8', download_root=sys.argv[1])" "$T/whisper" \
    && touch "$T/whisper.ok" || failed+=("Word timing")
fi
if ! links_ok && [ -x "$PY" ] && [ -x "$UV" ]; then
  echo; echo "Reading channels"
  "$UV" pip install --python "$PY" -U "yt-dlp[default,deno]" || failed+=("Reading channels (only needed to study other channels)")
fi
blender_get() {
  get "$BLENDER" "$T/blender.dmg" "$BLENDER_SIZE" || get "$BLENDER2" "$T/blender.dmg" "$BLENDER_SIZE" || return 1
  [ "$(shasum -a 256 "$T/blender.dmg" | cut -d' ' -f1)" = "$BLENDER_SHA" ] || { echo "The Blender download is not the original file. It was not opened."; mv "$T/blender.dmg" "$T/blender-bad.dmg"; return 1; }
  mkdir -p "$T/blender-disk" && hdiutil attach "$T/blender.dmg" -nobrowse -readonly -quiet -mountpoint "$T/blender-disk" || return 1
  cp -R "$T/blender-disk/Blender.app" "$T/Blender.app"; local copied=$?
  hdiutil detach "$T/blender-disk" -quiet
  [ -x /usr/bin/trash ] && /usr/bin/trash "$T/blender.dmg"
  return $copied; }
if ! blender_ok; then
  echo; echo "Blender"
  blender_get && blender_ok || failed+=("Blender (only the blocky look needs it)")
fi
echo
if [ "$MODE" = ask ] && packages_ok && [ ! -e "$T/google-key.txt" ]; then (cd "$HERE" && "$PY" -m vss key --optional); echo; fi
[ -x "$PY" ] && (cd "$HERE" && "$PY" -m vss doctor)
if ! { packages_ok && voice_ok && words_ok; }; then
  echo; echo "NOT READY. Still missing:"; printf '  %s\n' "${failed[@]}"
  echo "Assistant: run this installer again, it carries on where it stopped. If it fails twice, tell the person what is missing and why. Don't promise a video yet."
  exit 1
fi
list=""; for f in ${failed[@]+"${failed[@]}"}; do list="${list:+$list; }$f"; done
next "$list"
