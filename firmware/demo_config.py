"""Pins and settings for the bot00 demo.

Two CyberBrick receiver boards, each with its ESP32-C3 chip and its own 7.4 V pack. One leads: it runs the web page and tells the
other over Wi-Fi what to do. They can share the work in two ways:
  FRONT (leads): front wheels and both flip servos.          BACK: back wheels.
  RIGHT (leads): the two right wheels and the right servo.   LEFT: the two left wheels and the left servo.
Never mix the two ways. The same program also runs on one Maker-ESP32, which has its motor drivers on board and sits on the metal chassis with ordinary tyres
(see CHASSIS.md), and on one Pico 2 W or ESP32-S3 with separate motor drivers."""
import os
import sys

WIFI_NAME = "bot00"
WIFI_PASSWORD = "wakeywakey"          # at least 8 characters. It is public in this repository: change it if you mind

try:
    from board_role import ROLE       # "front", "back", "right" or "left", written by install-demo.sh
except ImportError:
    ROLE = None

CHIP = sys.platform
if CHIP == "esp32":
    CHIP = "c3" if ROLE or "C3" in os.uname().machine else "s3" if "S3" in os.uname().machine else "maker"
TWO_BOARDS = CHIP == "c3"
SLIDES = CHIP != "maker"              # mecanum wheels go sideways; ordinary tyres only go forward and back, and turn
FLIPS = CHIP != "maker"               # the servos that raise and lower the phone

# Two signal pins per motor. CyberBrick pins are the ones in Bambu Lab's own bbl/motors.py and bbl/servos.py.
if TWO_BOARDS:
    M1, M2, S1, S3 = (4, 5), (6, 7), 3, 1
    MOTORS = {"front": {"fl": M1, "fr": M2}, "back": {"bl": M1, "br": M2}, "right": {"fr": M1, "br": M2}, "left": {"fl": M1, "bl": M2}}[ROLE or "front"]
    # Servo 0 is the left one, 1 the right one. Front board: S3 and S1, on opposite sides of the board, because each side may give its
    # servos only 2 A. Right and left board: one servo each, and S1 and S3 carry the same signal, so either socket works.
    SERVOS = {"front": {0: (S3,), 1: (S1,)}, "back": {}, "right": {1: (S1, S3)}, "left": {0: (S1, S3)}}[ROLE or "front"]
    MIN_DUTY, MAX_DUTY = 0.22, 0.70   # the motors are rated 6 V; a full pack gives 8.4 V: never above 70%
elif CHIP == "s3":
    MOTORS = {"fl": (4, 5), "fr": (6, 7), "bl": (15, 16), "br": (17, 18)}
    SERVOS = {0: (8,), 1: (9,)}
    MIN_DUTY, MAX_DUTY = 0.35, 1.0    # only with a motor supply of 6 V or less
elif CHIP == "maker":                 # nulllab Maker-ESP32, sockets M1 to M4. Its four small switches must be on the motor side, or M3 and M4 stay still
    MOTORS = {"br": (27, 13), "bl": (4, 2), "fr": (17, 12), "fl": (14, 15)}
    SERVOS = {}
    MIN_DUTY, MAX_DUTY = 0.30, 0.70   # as above: 6 V motors on a 7.4 V pack, never above 70%
else:                                 # Pico 2 W: the numbers are GP numbers
    MOTORS = {"fl": (2, 3), "fr": (4, 5), "bl": (6, 7), "br": (8, 9)}
    SERVOS = {0: (14,), 1: (15,)}
    MIN_DUTY, MAX_DUTY = 0.35, 1.0

# The person radar HLK-LD2450 is set aside for a later version: False leaves it, its button and its two sockets alone.
# It works only on the Maker-ESP32: its three wires fit one servo socket. Its Tx goes to the first pin, 26. The second
# pin is never wired, but must be named, or the chip would take a motor's. The pings also come from a passive buzzer on BUZZER, if there is one.
PERSON_RADAR = False
RADAR_PINS = (26, 33), 25
RADAR, BUZZER = RADAR_PINS if PERSON_RADAR and CHIP == "maker" else (None, None)
RADAR_NEAR = 5000                     # millimetres: a person closer than this gets the other ping. The radar's own limit is 6000
RADAR_MIRROR = True                   # True: mounted with its plug end down. Change this if left and right come out swapped

LEADS = not TWO_BOARDS or ROLE not in ("back", "left")
PARTNER = {"front": "back", "back": "front", "right": "left", "left": "right"}.get(ROLE or "front") if TWO_BOARDS else None
FAR_WHEELS = {"back": ("bl", "br"), "left": ("fl", "bl")}.get(PARTNER if LEADS else ROLE, ("bl", "br"))      # the wheels of the board that follows
FAR_SERVO = 0 if "left" in (ROLE, PARTNER) else None                                                          # and its servo

MOTOR_HZ = 1000
RAMP = 3.5                            # full speed changes per second
SIDE_UP = 0.6                         # sideways speed limit while the phone is up: the body is narrow, and a door strip could trip it
CUT_MS = 500                          # no word from the controls for this long: stop
LINK_PORT, LINK_MS = 4210, 300        # the two boards stop if they lose each other for this long
FLIP_MS = 250                         # with a servo on each board: the flip waits when the other board has not answered for this long;
                                      # messages between two real boards came up to 90 ms late
PLAY_MS = FLIP_MS                     # so both boards play the flip this much late, by one shared clock, and the two servos move as one;
                                      # as long as FLIP_MS, so a lost board is noticed before this one has moved on without it

# The phone's angle: 0 asleep, flat with the screen up; 76 awake; 90 upright; 120 looking down
ASLEEP, AWAKE, UPRIGHT, DOWN = 0.0, 76.0, 90.0, 120.0
GEAR = 25 / 20                        # a servo turns this much further than the phone: teeth of the half gear's full circle over the servo gear's
FLIP_SPEED = 75.0 if FAR_SERVO is None else 60.0     # degrees per second at the fastest
US_MID, US_PER_DEG = 1500, 11.1       # servo pulse with the phone at 60 degrees, and per degree of the servo (180-degree servos, 500 to 2500)
US_REACH = 900                        # never further than this from the middle: a servo pushed against its own end stop overheats
