# bot00 on a metal chassis, without a phone

**In development.** The next bot00 drives on a ready-made metal chassis, and a small screen with its own camera, microphone and speaker replaces the phone.
The wheel program and the printed parts are drawn, written and tested on a computer. Next: the first print and the first drive on the real chassis, then the face.

![The finished front on the chassis](hardware/chassis/finished.png)

About 93 mm tall, to fit under a bed 100 mm up; 146 mm wide and about 230 mm long. Some sizes are read off photos, so the printed parts have slots where it matters.

**In this guide:** [Parts](#parts) · [Print](#print) · [Build](#build) · [Wire it](#wire-it) · [Load the program](#load-the-program) · [Scan for people](#scan-for-people) · [First drive](#first-drive)

## Parts

| Part | What for | Where |
|---|---|---|
| Hiwonder 4WD Chassis Car Kit | Lower metal deck, 4 geared motors, 4 wheels with ordinary tyres | [Hiwonder](https://hiwonder.com/products/4wd-chassis-car-kit) |
| Maker-ESP32 by nulllab | Wheels and sensors: one board with four motor drivers | [maker's page](https://github.com/nulllaborg/maker-esp32) |
| Hiwonder WonderLLM, ESP32-P4C5 version | Face, eyes, ears and voice. In development | [Hiwonder](https://www.hiwonder.com/products/wonderllm); check the version |
| HLK-LD2450 with its 4-wire cable | Finds people, also in the dark | [manual](https://www.elemon.com.ar/images/productos/hojas-de-datos/radar-modulos/hlk-ld2450.pdf) |
| VL53L5CX distance sensor | Obstacles ahead. In development | [Adafruit 6503](https://www.adafruit.com/product/6503) |
| VL53L1X distance sensor | "Am I under something?" Goes into the low cover, later | [Adafruit 3967](https://www.adafruit.com/products/3967) |
| 2 STEMMA QT to female socket cables | One for each distance sensor | [Adafruit 4397](https://www.adafruit.com/products/4397) |
| 7.4 V pack with its switch | Power | came with the [first robot](README.md) |
| Lead with a 5.5 x 2.1 mm round plug | From the pack switch to the board | any electronics shop |
| Small passive buzzer | If the robot itself should ping | any electronics shop |

| Screws and small things | How many | Where they go |
|---|---|---|
| M3 x 10 | 10 | 4 plate to bracket, 4 into the WonderLLM, 2 into the sensor bridge |
| M3 x 16 | 2 | bracket to deck |
| M3 nuts | 6 | 4 in the plate, 2 under the deck |
| M2.5 x 6 | 4 | distance sensor; or foam tape |
| Cable ties, 2.5 mm | 6 | board 2, pack 1, leads 3 |
| Foam tape | a little | pack switch |

![The real WonderLLM and the holes in the lower deck](hardware/chassis/photos.png)

## Print

**First, on paper:** print [check_sizes.pdf](hardware/chassis/check_sizes.pdf) at 100% and lay your real parts on it. It takes two minutes and shows whether the holes match.

![The four print files](hardware/chassis/parts.png)

| File | What it is |
|---|---|
| [chassis_1_face_plate_R1.stl](hardware/chassis_1_face_plate_R1.stl) | Holds the WonderLLM, with the radar's slot beside it |
| [chassis_2_deck_bracket_R1.stl](hardware/chassis_2_deck_bracket_R1.stl) | Carries the plate on the metal deck, with its two clamp plates |
| [chassis_3_sensor_bridge_R1.stl](hardware/chassis_3_sensor_bridge_R1.stl) | Holds the distance sensor over the two USB-C sockets, which stay free |
| [chassis_4_board_tray_R1.stl](hardware/chassis_4_board_tray_R1.stl) | Keeps the Maker-ESP32 off the metal deck |

Or [see the whole folder](hardware/). PETG, 0.2 mm layers, 4 walls, 40% infill, no supports, 100% scale, each as the file opens. About 64 g together.

R1 is checked on a computer, for clashes and strength; its first print is next. Start with file 4: the first drive needs only that one. Files 1 to 3 are for the face and the sensors.

## Build

Battery out. For the first drive do steps 1 and 2, then go to [Wire it](#wire-it); the front can follow later.

**1. Strip the chassis.** Take off the top plate and its four brass spacers. Keep the screws.

![Step 1](hardware/chassis/step1.png)

**2. Board, pack and switch.** Lay the tray on the deck, right behind the middle, with the board on it: USB and round socket to the back. Two ties go round board, tray and deck; keep them off the small parts. The pack goes in the middle, in front of the board, with its front end at least 26 mm behind the deck's front edge: the bracket needs that room.

![Step 2](hardware/chassis/step2.png)

**3. Plate and bracket.** Press four M3 nuts into the six-sided pockets. Screw the bracket on from behind with four **M3 x 10**, at first in the middle of its slots. Longer screws would press on the WonderLLM.

![Step 3](hardware/chassis/step3.png)

**4. Radar, WonderLLM, sensor.** Plug the lead into the radar, then slide the radar in from above: **the four gold squares up**, gold side to the front. Lead it back through the long opening and hold it with a tie through the two small slots; that also keeps the radar in. The WonderLLM's own lead comes after step 5.

![Step 4](hardware/chassis/step4.png)

**5. Screw them on from behind.** Four M3 x 10 go into the WonderLLM's brass threads. Turn them by hand: if one gets stiff before its head touches the plate, stop and put a washer under it. Two more M3 x 10 hold the sensor bridge. Now push the WonderLLM's 4-pin plug in from the side, through the window in the radar's tower, and lead its wires back through the same long opening.

![Step 5](hardware/chassis/step5.png)

**6. Onto the deck.** M3 x 16 through clamp plate, bracket and the front spacers' holes, nut under the deck. Push the bracket forward until the plate stands clear of the deck's edge, then tighten. Nothing may touch the wheels. To raise or lower the face by up to 3.5 mm, loosen the four screws of step 3.

![Step 6](hardware/chassis/step6.png)

![From behind](hardware/chassis/back.png)

Ordinary tyres do not go sideways: this body drives forward and back and turns on the spot. The program knows that, and tells the brain.

## Wire it

![Every socket on the Maker-ESP32](hardware/chassis_wiring.png)

For the first drive you need only the four motors and the pack.

| Socket | Goes to |
|---|---|
| M1 / M2 | Back right / back left motor |
| M3 / M4 | Front right / front left motor |
| Round socket | Pack switch, then the 7.4 V pack |
| Servo socket 26 | Radar: GND, 5 V, and its **Tx** on the signal pin. Its Rx stays empty |
| Servo socket 25 | If you like: a passive buzzer, so the robot pings by itself |

- The four small switches next to M4 must be on the **motor** side, or the two front wheels stay still.
- Check + and - of the round plug with a meter before you plug it in.
- Keep the two distance sensors on 3.3 V: their signal wires follow their supply, and the board's pins take no more than 3.3 V.
- Before the radar or the WonderLLM goes on: the board's 5 V pins must read 4.75 to 5.2 V. Before the WonderLLM goes on, also check that its two signal wires carry no more than 3.3 V.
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

## Scan for people

The radar's code is written and tested on a computer with pretend signals; its first run on the robot is next.

- It is off until you ask: press **Scan for people** on the robot's page, or say "scan" or "stop scanning" to [bot00's brain](https://github.com/phillipzakas/bot00-brain).
- A slow ping means it is searching. A quick double ping means someone is less than 5 m away: the closer, the higher and quicker. The page shows distance and side.
- The pings come from the phone or computer that shows the page, and from the buzzer if there is one.
- It waits while the robot drives: to a radar, its own movement looks like people.
- It finds what moves. Someone who sits very still can be missed, and a pet or a swinging curtain can look like a person.
- [Its manual](https://www.elemon.com.ar/images/productos/hojas-de-datos/radar-modulos/hlk-ld2450.pdf) recommends 1.5 to 2 m above the floor. This robot is much lower, so the real range needs a test.
- Mount it with the end that has four gold squares up, nothing metal in front. If left and right come out swapped, set `RADAR_MIRROR` in `firmware/demo_config.py`.

## First drive

1. Stand the robot on a box with **all four wheels free**. Front left may twitch when you switch on.
2. Unplug USB, switch the pack on, then the board.
3. Join the Wi-Fi `bot00` (password `wakeywakey`) and open `http://192.168.4.1/setup`. Press Test for each wheel; press Reverse if it turns backward.
4. Put it on the floor and open `http://192.168.4.1`. Hold an arrow to move, let go to stop.

If it hums but does not turn on the spot, raise `MIN_DUTY` for the Maker-ESP32 in `firmware/demo_config.py` a little, never `MAX_DUTY`.

[bot00's brain](https://github.com/phillipzakas/bot00-brain) can steer this body too; see "The brain at the wheel" in the [main guide](README.md).
Please read [Safety and responsible use](SAFETY.md) first. Tests without a robot: `python3 firmware/test_chassis.py` and `python3 firmware/test_radar.py`.
