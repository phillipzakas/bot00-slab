# bot00 on a metal chassis, without a phone

**In development.** The next bot00 drives on a ready-made metal chassis, and a small screen with its own camera, microphone and speaker replaces the phone.
The wheel program and the board tray are written, drawn and tested on a computer; the first drive on the real chassis is next. The front is a scale drawing, and its print files follow once the USB-C power plug has been measured. The display board, camera and speaker are drawn to their measured sizes.

![The front on the chassis](hardware/chassis/finished.png)

As drawn: about 94 mm tall, to fit under a bed 100 mm up; 146 mm wide and about 215 mm long. The front is one closed, rounded mask, 37 mm wide and 16 mm deep. Open are only the screen, the camera and the distance sensor. The speaker lies flat on the deck behind the face and plays upwards.

![The front, and what sits in it](hardware/chassis/front.png)

Its flat underside is 26 mm above the floor, so it passes over carpet edges and steps up to 3/4 inch (19 mm) with about 7 mm to spare, on paper.

![Over a 3/4 inch step](hardware/chassis/bump.png)

**In this guide:** [Parts](#parts) · [Print](#print) · [Build](#build) · [Wire it](#wire-it) · [Load the program](#load-the-program) · [First drive](#first-drive) · [Set aside for later](#set-aside-for-later)

## Parts

| Part | What for | Where |
|---|---|---|
| Hiwonder 4WD Chassis Car Kit | Lower metal deck, 4 geared motors, 4 wheels with ordinary tyres | [Hiwonder](https://hiwonder.com/products/4wd-chassis-car-kit) |
| Maker-ESP32 by nulllab | Wheels and sensors: one board with four motor drivers | [maker's page](https://github.com/nulllaborg/maker-esp32) |
| LAFVIN LB009: ESP32-S3 with a 1.69 inch screen, microphone and speaker | Face, eyes, ears and voice. In development | [LAFVIN](https://lafvintech.com/products/lafvin-esp32-s3-1-69-inch-development-board-1-69-inch-lcd-display-support-ai-vision-and-speech), with [its manual](https://lafvinesp32-s3-169lcd2.readthedocs.io/en/latest/about_this_kit.html) and [example code](https://github.com/lafvintech/LAFVIN-ESP32S3-1.69-LCD) |
| OV2640 camera on a 75 mm ribbon, lens about 10 mm across | Looks forward above the screen; the LB009's own camera sits on its back. An OV2640 already works on the LB009 | any electronics shop |
| USB-C lead | 5 V from the Maker-ESP32 to the LB009 | any electronics shop |
| VL53L5CX distance sensor | Obstacles ahead. In development | [Pololu 3417](https://www.pololu.com/product/3417), 13 x 18 mm. Larger boards do not fit under the screen |
| VL53L1X distance sensor | "Am I under something?" Goes into the low cover, later | [Adafruit 3967](https://www.adafruit.com/products/3967) |
| 4 thin leads with a female socket | Soldered to the VL53L5CX | any electronics shop |
| STEMMA QT to female socket cable | For the VL53L1X, later | [Adafruit 4397](https://www.adafruit.com/products/4397) |
| 7.4 V pack with its switch | Power | came with the [first robot](README.md) |
| Lead with a 5.5 x 2.1 mm round plug | From the pack switch to the board | any electronics shop |

| Small things | How many | Where they go |
|---|---|---|
| Cable ties, 2.5 mm | 6 | board 2, pack 1, the rest for leads |
| Foam tape | a little | pack switch |

The front will also need a few M3 screws; the list follows with its print files.

## Print

**First, on paper:** print [check_sizes.pdf](hardware/chassis/check_sizes.pdf) at 100% and lay your real parts on it.

| File | What it is |
|---|---|
| [chassis_4_board_tray_R1.stl](hardware/chassis_4_board_tray_R1.stl) | Keeps the Maker-ESP32 off the metal deck |

PETG, 0.2 mm layers, 4 walls, 40% infill, no supports, 100% scale, as the file opens. About 9 g. The first drive needs only this one. It is checked on a computer; its first print is next.

## Build

Battery out. These two steps are all the first drive needs.

**1. Strip the chassis.** Take off the top plate and its four brass spacers. Keep the screws.

![Step 1](hardware/chassis/step1.png)

**2. Board, pack and switch.** Lay the tray on the deck, right behind the middle, with the board on it: USB and round socket to the back. Two ties go round board, tray and deck; keep them off the small parts. The pack goes in the middle, in front of the board, with its front end at least 30 mm behind the deck's front edge: the speaker and the front will need that room.

![Step 2](hardware/chassis/step2.png)

Ordinary tyres do not go sideways: this body drives forward and back and turns on the spot. The program knows that, and tells the brain.

## Wire it

![Every socket on the Maker-ESP32](hardware/chassis_wiring.png)

For the first drive you need only the four motors and the pack.

| Socket | Goes to |
|---|---|
| M1 / M2 | Back right / back left motor |
| M3 / M4 | Front right / front left motor |
| Round socket | Pack switch, then the 7.4 V pack |

- The four small switches next to M4 must be on the **motor** side, or the two front wheels stay still.
- Check + and - of the round plug with a meter before you plug it in.
- Distance sensor: VIN to 3.3 V, GND to GND, SDA to pin 21, SCL to pin 22. Its program is in development.
- Keep the two distance sensors on 3.3 V: their signal wires follow their supply, and the board's pins take no more than 3.3 V.
- Before the LB009 goes on: the board's 5 V pins must read 4.75 to 5.2 V. It gets its power through its USB-C socket, never through its battery socket, which is for a single 3.7 V lithium cell.
- Another camera than the one tested? Plug it in only if its ribbon matches the LB009's socket: same number of contacts, same order.
- The motors are rated 6 V, so the program never gives them more than 70% of a full pack. Do not hold a wheel still while it is powered.

## Load the program

Pack switched off, board on the computer with a micro-USB cable that carries data:

```bash
cd firmware && ./new-maker.sh
```

once for a new board. It copies what is on the board to `~/.bot00`, then puts [MicroPython](https://micropython.org/download/ESP32_GENERIC/) on it. Then:

```bash
./install-demo.sh
```

## First drive

1. Stand the robot on a box with **all four wheels free**. Front left may twitch when you switch on.
2. Unplug USB, switch the pack on, then the board.
3. Join the Wi-Fi `bot00` (password `wakeywakey`) and open `http://192.168.4.1/setup`. Press Test for each wheel; press Reverse if it turns backward.
4. Put it on the floor and open `http://192.168.4.1`. Hold an arrow to move, let go to stop.

If it hums but does not turn on the spot, raise `MIN_DUTY` for the Maker-ESP32 in `firmware/demo_config.py` a little, never `MAX_DUTY`.

[bot00's brain](https://github.com/phillipzakas/bot00-brain) can steer this body too; see "The brain at the wheel" in the [main guide](README.md).
Please read [Safety and responsible use](SAFETY.md) first. Tests without a robot: `python3 firmware/test_chassis.py` and `python3 firmware/test_radar.py`.

## Set aside for later

A person radar (HLK-LD2450) is planned for a later version. Its program is kept and still tested on a computer, but it is switched off: `PERSON_RADAR` in `firmware/demo_config.py`.
