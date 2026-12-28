#!/usr/bin/env python3
"""Writes brain_settings.py, which lets bot00's brain steer this robot. Run it on your computer, then run install-demo.sh.
    ./brain-settings.py bot.example.com          or with a port: bot.example.com:8443
It asks for your Wi-Fi and the body key. What you type for the password and the key is not shown.
With BODY_KEY set in the environment it does not ask for the key."""
import getpass
import os
import sys

if len(sys.argv) != 2 or sys.argv[1].startswith("-") or "/" in sys.argv[1]:
    sys.exit(__doc__)
host, _, port = sys.argv[1].partition(":")
if not host or not (port or "443").isdigit():
    sys.exit("The address should look like bot.example.com or bot.example.com:8443")
print("The robot's chip only sees 2.4 GHz Wi-Fi.")
wifi = input("Home Wi-Fi name: ").strip()
password = getpass.getpass("Home Wi-Fi password (not shown): ")
key = (os.environ.get("BODY_KEY") or getpass.getpass("Body key, BODY_KEY in the brain's .env (not shown): ")).strip()
if not wifi or not key:
    sys.exit("The Wi-Fi name or the body key is missing. Nothing was written.")
if password and not 8 <= len(password.encode()) <= 63:
    sys.exit("A Wi-Fi password has 8 to 63 characters. Nothing was written.")
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brain_settings.py")
fd = os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)      # only you can read it
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write("HOME_WIFI = %r\nHOME_PASSWORD = %r\nBRAIN_HOST = %r\nBRAIN_PORT = %d\nBODY_KEY = %r\n" % (wifi, password, host, int(port or 8444), key))
os.replace(path + ".new", path)
print("Saved. Next: plug in the board with the web page (RIGHT or FRONT) and run ./install-demo.sh right (or front)")
