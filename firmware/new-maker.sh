#!/usr/bin/env bash
# Gets a new Maker-ESP32 ready: puts MicroPython on it, over USB. Once per board. Then run ./install-demo.sh
# The board's own program is first copied to ~/.bot00/maker-backup-<its number>.bin
#   ./new-maker.sh                 get it ready (loads MicroPython from micropython.org)
#   ./new-maker.sh --restore FILE  put a copy back
set -euo pipefail
cd "$(dirname "$0")"
VERSION="ESP32_GENERIC-20260824-v1.29.0.bin"
case "${1:-}" in "") ;; --restore) [ -s "${2:-}" ] || { echo "Say which copy: ./new-maker.sh --restore ~/.bot00/maker-backup-....bin"; exit 1; };; *) echo "Use: ./new-maker.sh, or ./new-maker.sh --restore FILE"; exit 1;; esac
PORT="${CHIP_PORT:-$(ls /dev/cu.usbserial* /dev/cu.wchusbserial* /dev/cu.usbmodem* /dev/ttyUSB* /dev/ttyACM* 2>/dev/null | head -1 || true)}"
[ -n "$PORT" ] || { echo "No board found on USB. Use a micro-USB cable that carries data, not only power."; exit 1; }
echo "Board found at $PORT"
[ -x ../.venv-chip/bin/python ] && ../.venv-chip/bin/python -c "" 2>/dev/null || python3 -m venv --clear ../.venv-chip
../.venv-chip/bin/python -c "import esptool, mpremote" 2>/dev/null || { echo "Setting up the tools, one time..."; ../.venv-chip/bin/python -m pip install --quiet --disable-pip-version-check "esptool>=5,<6" mpremote; }
tool() { ../.venv-chip/bin/python -m esptool --port "$PORT" --baud 460800 "$@"; }
SEEN="$(tool flash-id 2>&1)" || { echo "$SEEN" | tail -3; echo "The board does not answer. Unplug it, plug it in again and rerun."; exit 1; }
# only a plain ESP32: MicroPython for it would not start on an S3, C3 or other kind
echo "$SEEN" | grep -qE 'ESP32-(S[0-9]|C[0-9]|H[0-9]|P[0-9])' && { echo "This is not a Maker-ESP32: another kind of ESP32 answered. Nothing was changed."; exit 1; }
echo "$SEEN" | grep -qE 'Detected flash size: *4MB' || { echo "Expected 4 MB of memory. Nothing was changed."; exit 1; }
if [ "${1:-}" = --restore ]; then tool write-flash 0 "$2"; echo "The copy is back on the board."; exit 0; fi
ID="$(echo "$SEEN" | sed -nE 's/^(BASE )?MAC: *([0-9a-f:]+).*/\2/p' | head -1 | tr -d ':')"
[ -n "$ID" ] || { echo "Could not read the board's number. Nothing was changed."; exit 1; }
SAFE="$HOME/.bot00/maker-backup-$ID.bin"
if [ ! -s "$SAFE" ]; then
  echo "Copying what is on the board to $SAFE (about 2 minutes)..."
  mkdir -p "$HOME/.bot00"; (umask 077; tool read-flash 0 0x400000 "$SAFE.part") || { echo "The copy failed, so nothing was changed on the board."; exit 1; }
  mv "$SAFE.part" "$SAFE"
fi
NEW="$(mktemp -d)"; trap 'rm -rf "$NEW"' EXIT
echo "Loading MicroPython from micropython.org..."
curl -fsS --proto '=https' -o "$NEW/mp.bin" "https://micropython.org/resources/firmware/$VERSION"
[ "$(head -c 1 "$NEW/mp.bin" | xxd -p)" = e9 ] && [ "$(wc -c < "$NEW/mp.bin")" -gt 1000000 ] || { echo "The download is not MicroPython. Nothing was changed."; exit 1; }
tool erase-flash
tool write-flash 0x1000 "$NEW/mp.bin"
echo
echo "Done. Now run ./install-demo.sh"
