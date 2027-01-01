# bot00 on a metal chassis, without a phone

**In development.** The next bot00 drives on a ready-made metal chassis, and a small screen with its own camera, microphone and speaker replaces the phone.
The wheel program is written and tested on a computer. Next: the first drive on the real chassis, then the face.

![The robot from the side, the front and above](hardware/chassis.png)

Sizes are read off photos. About 92 mm tall with a low cover, to fit under a bed 100 mm up.

| Job | Part |
|---|---|
| Body, motors, wheels | Hiwonder 4WD Chassis Car Kit: the lower metal deck, 4 geared motors, 4 wheels with ordinary tyres |
| Wheels and sensors | [Maker-ESP32](https://github.com/nulllaborg/maker-esp32) by nulllab: one board with four motor drivers |
| Face, eyes, ears and voice | Hiwonder WonderLLM (ESP32-P4 and C5). In development |
| Finds people, also in the dark | HLK-LD2450 radar, 15 x 44 mm, upright beside the display |
| Power | One 7.4 V pack with its switch, and a lead with a 5.5 x 2.1 mm round plug |
| Obstacles ahead, and "am I under something?" | Distance sensors VL53L5CX and VL53L1X. In development |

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
