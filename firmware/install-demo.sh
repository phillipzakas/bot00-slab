#!/usr/bin/env bash
# Put the bot00 demo on a chip over USB. CyberBrick chips already run MicroPython; a Maker-ESP32 gets it with ./new-maker.sh; a Pico 2 W or ESP32-S3 needs it first.
# Two CyberBrick chips can share the work in two ways. Use one pair, never a mix:
#   ./install-demo.sh front       web page, front wheels, both flip servos
#   ./install-demo.sh back        back wheels
# or
#   ./install-demo.sh right       web page, the two right wheels, the right flip servo
#   ./install-demo.sh left        the two left wheels, the left flip servo
#   ./install-demo.sh             one Maker-ESP32, Pico 2 W or ESP32-S3 that does everything
#   ./install-demo.sh --restore   put back the program that was on the chip before
# The chip's own start files are renamed, not erased: boot_before_demo.py and main_before_demo.py.
# On a CyberBrick chip everything readable on it is first copied to ~/.bot00/cyberbrick-backup-<chip id>.
set -euo pipefail
cd "$(dirname "$0")"
ROLE="${1:-one}"
case "$ROLE" in front|back|right|left|one|--restore) ;; *) echo "Use: ./install-demo.sh front | back, or right | left, or --restore   (or nothing for a single Maker-ESP32, Pico or ESP32-S3)"; exit 1;; esac
port() { if [ -n "${CHIP_PORT:-}" ]; then echo "$CHIP_PORT"; else ls /dev/cu.usbmodem* /dev/cu.usbserial* /dev/cu.wchusbserial* /dev/ttyACM* /dev/ttyUSB* 2>/dev/null | head -1 || true; fi; }
wait_port() { PORT=""; for _ in $(seq 1 20); do PORT="$(port)"; [ -n "$PORT" ] && return 0; sleep 0.5; done; return 1; }
PORT="$(port)"
[ -n "$PORT" ] || { echo "No chip found on USB. Use a DATA cable. If a drive named RP2350 shows up, put MicroPython on it first (micropython.org/download)."; exit 1; }
echo "Chip found at $PORT"
if [ -z "${MPREMOTE:-}" ] && ! { [ -x ../.venv-chip/bin/python ] && ../.venv-chip/bin/python -c "import mpremote" 2>/dev/null; }; then      # also when the project folder was moved
  echo "Setting up the copy tool (mpremote), one time..."
  python3 -m venv --clear ../.venv-chip
  ../.venv-chip/bin/python -m pip install --quiet --disable-pip-version-check mpremote
fi
MP="${MPREMOTE:-../.venv-chip/bin/mpremote}"
# "resume" matters: without it the tool restarts the chip each time, and a CyberBrick's own program starts again and never gives way
chip() { "$MP" connect "$PORT" resume "$@"; }
hush() {   # stop the program on the chip and wait until it listens
  for _ in 1 2 3 4 5 6; do
    wait_port || return 1
    [ "$(chip exec "print('ready')" 2>/dev/null | tr -d '\r\n')" = ready ] && return 0
    sleep 1
  done; return 1
}
fresh() { "$MP" connect "$PORT" resume reset >/dev/null 2>&1 || true; sleep 2; }
hush || { echo "The chip does not listen. Unplug it, plug it in again and rerun. A new Maker-ESP32 needs ./new-maker.sh first."; exit 1; }

if [ "$ROLE" = "--restore" ]; then
  chip exec "
import os
f = os.listdir(); n = 0
for k in ('boot', 'main'):
    old = k + '_before_demo.py'
    if old in f:
        if k + '.py' in f: os.remove(k + '.py')
        os.rename(old, k + '.py'); n += 1
if n and 'main_before_demo.py' not in f and 'main.py' in f:
    os.remove('main.py')
print('The earlier program is back.' if n else 'There is no earlier program on this chip.')"
  fresh
  exit 0
fi

KIND="$(chip exec "
import os
k = 'C3' in os.uname().machine
try:
    import bbl_product; k = True      # Bambu Lab's own firmware
except ImportError: pass
print('c3' if k else 'other')" | tr -d '\r\n')"
if [ "$KIND" = c3 ] && [ "$ROLE" = one ]; then echo "This is an ESP32-C3 chip (CyberBrick). Say which board it is for: ./install-demo.sh right or left (or front or back)"; exit 1; fi
if [ "$KIND" != c3 ] && [ "$ROLE" != one ]; then echo "This chip is not a CyberBrick (ESP32-C3). Run ./install-demo.sh with nothing after it."; exit 1; fi

if [ "$KIND" = c3 ]; then
  ID="$(chip exec "import machine, binascii; print(binascii.hexlify(machine.unique_id()).decode())" | tr -d '\r\n')"
  case "$ID" in ""|*[!0-9a-f]*) echo "Could not read the chip's id (got: $ID). Nothing was changed."; exit 1;; esac
  SAFE="$HOME/.bot00/cyberbrick-backup-$ID"
  if [ ! -d "$SAFE" ]; then
    echo "Copying what is on the chip to $SAFE ..."
    mkdir -p "$SAFE.part"
    chip cp -r :. "$SAFE.part/" >/dev/null || { echo "The backup failed, so nothing was changed on the chip."; exit 1; }
    mv "$SAFE.part" "$SAFE"
  fi
fi

chip exec "
import os
f = os.listdir()
def ours(n):
    with open(n) as h: top = h.read(60)
    return 'bot00 demo' in top or 'Slab demo' in top      # the second: its earlier name
for k in ('main', 'boot'):
    n, old = k + '.py', k + '_before_demo.py'
    if n in f and old not in f and not ours(n):
        with open(n) as h: body = h.read(4000)
        if k == 'main' or 'rc_main' in body or 'import' in body:
            os.rename(n, old); print('Kept', n, 'as', old)"
fresh; hush || { echo "The chip did not come back. Unplug it, plug it in again and rerun."; exit 1; }      # now without its old program
TMP="$(mktemp)"; trap 'rm -f "$TMP"' EXIT
if [ "$ROLE" != one ]; then echo "ROLE = \"$ROLE\"" > "$TMP"; chip cp "$TMP" :board_role.py >/dev/null; fi
FILES="demo_config.py link.py motion.py radar.py web.py drive.html face.html setup.html main.py"
if [ "$ROLE" = back ] || [ "$ROLE" = left ]; then FILES="demo_config.py link.py motion.py main.py"; elif [ -f brain_settings.py ]; then FILES="brain_link.py brain_settings.py $FILES"; fi
for f in $FILES; do echo "  $f"; chip cp "$f" ":$f" >/dev/null; done
fresh
echo
[ "$ROLE" = one ] || echo "Done: this chip goes on the $(echo "$ROLE" | tr a-z A-Z) board. Mark it."
[ "$ROLE" = back ] || [ "$ROLE" = left ] && exit 0
NAME="$(sed -n 's/^WIFI_NAME = "\([^"]*\)".*/\1/p' demo_config.py)"; PASS="$(sed -n 's/^WIFI_PASSWORD = "\([^"]*\)".*/\1/p' demo_config.py)"
echo "Join the Wi-Fi \"$NAME\" (password: $PASS), then open http://192.168.4.1/setup"
