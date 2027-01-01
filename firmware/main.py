"""bot00 demo: drive four wheels and flip the phone, from a web page the chip serves on its own Wi-Fi.
Runs on MicroPython on two CyberBrick receiver boards, or on one Maker-ESP32, Pico 2 W or ESP32-S3. Pins are in demo_config.py; build steps in README.md."""
try:
    import asyncio
except ImportError:                    # older MicroPython
    import uasyncio as asyncio
import json
import time

import machine
import network
from machine import PWM, Pin

import demo_config as cfg
from motion import Motion

ESP = cfg.CHIP != "rp2"


class Motor:
    """Two pins: one pulses, the other stays low. Only the pulsing pin owns a PWM channel (an ESP32-C3 has six)."""

    def __init__(self, pins):
        self.pins, self.pwm, self.on, self.duty = pins, None, None, 0
        for p in pins:
            Pin(p, Pin.OUT, value=0)

    def __call__(self, v):
        side = None if v == 0 else 0 if v > 0 else 1
        if side != self.on:
            if self.pwm:
                self.pwm.duty_u16(0)
                self.pwm.deinit()
                self.pwm = None
            for p in self.pins:
                Pin(p, Pin.OUT, value=0)
            self.on, self.duty = side, 0
            if side is not None:
                self.pwm = PWM(Pin(self.pins[side]), freq=cfg.MOTOR_HZ, duty_u16=0)
        d = int(min(1.0, abs(v)) * 65535)
        if self.pwm and d != self.duty:
            self.duty = d
            self.pwm.duty_u16(d)


class Servo:
    """One servo; its signal may go to more than one socket."""

    def __init__(self, pins):
        self.pins, self.pwm, self.us = pins, None, None
        for p in pins:
            Pin(p, Pin.OUT, value=0)

    def __call__(self, us):
        if us == self.us:
            return
        self.us = us
        d = 0 if us is None else int(us * 65535 // 20000)
        if self.pwm is None:
            self.pwm = [PWM(Pin(p), freq=50, duty_u16=d) for p in self.pins]
        else:
            for p in self.pwm:
                p.duty_u16(d)


def load():
    try:
        with open("slab_setup.json") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def save(d):
    with open("slab_setup.json", "w") as f:
        json.dump(d, f)


uart = machine.UART(2, 256000, rx=cfg.RADAR[0], tx=cfg.RADAR[1], rxbuf=512) if cfg.RADAR else None       # before the motors: see RADAR
motors = {k: Motor(p) for k, p in cfg.MOTORS.items()}
servos = {k: Servo(p) for k, p in cfg.SERVOS.items()}
clock = lambda: time.ticks_ms() / 1000
beat = [time.ticks_ms()]


def all_off():
    for m in motors.values():
        try:
            m(0)
        except Exception as e:
            print("motor off:", e)


hands = [None]                             # what else the timer should do each time: play the servo's movement


def guard(_):
    """From a timer, outside the main loop: moves the servo evenly, and if the loop hangs while the wheels turn, stops them."""
    if hands[0]:
        hands[0]()
    if time.ticks_diff(time.ticks_ms(), beat[0]) > 400 and any(m.on is not None for m in motors.values()):
        all_off()
        print("guard: wheels stopped")


def hotspot():
    ap = network.WLAN(network.AP_IF)
    if ESP:
        ap.active(True)
        ap.config(essid=cfg.WIFI_NAME, password=cfg.WIFI_PASSWORD, authmode=network.AUTH_WPA2_PSK)
    else:
        ap.config(essid=cfg.WIFI_NAME, password=cfg.WIFI_PASSWORD)
        ap.active(True)
        ap.config(pm=0xA11140)            # no radio naps: quicker answers
    for _ in range(100):
        if ap.active():
            break
        time.sleep_ms(50)
    return ap.ifconfig()[0]


def brain(web):
    """With a brain_settings.py on the chip: also join the home Wi-Fi and let bot00's brain steer. Without it nothing changes."""
    try:
        import brain_settings as s
    except ImportError:
        return
    from brain_link import run
    w = network.WLAN(network.STA_IF)

    async def home():
        """Looks for the home Wi-Fi now and then, and only while the robot lies still: each look takes the radio away from the other board."""
        wait = 0
        while True:
            m = web.m
            if w.isconnected():
                wait = 10
            elif wait <= 0 and not (m.live or m.show or any(m.want.values()) or m.angle > cfg.ASLEEP + 10):
                try:
                    w.active(True)
                    w.config(reconnects=0)       # one try each time, not one after the other
                    w.disconnect()
                except (OSError, ValueError):
                    pass
                try:
                    w.connect(s.HOME_WIFI, s.HOME_PASSWORD)
                    print("brain: looking for the home Wi-Fi")
                except OSError as e:             # never let this stop the robot's own controls
                    print("brain: Wi-Fi", e)
                wait = 30
            wait -= 1
            await asyncio.sleep(1)

    return asyncio.create_task(home()), asyncio.create_task(run(web, s, w.isconnected))


class Buzzer:
    """A passive buzzer: silent without one, too."""

    def __init__(self, pin):
        self.pin, self.pwm = pin, None
        Pin(pin, Pin.OUT, value=0)

    def __call__(self, hz):
        if self.pwm:
            self.pwm.deinit()
            self.pwm = None
            Pin(self.pin, Pin.OUT, value=0)
        if hz:
            self.pwm = PWM(Pin(self.pin), freq=hz, duty_u16=32768)


async def lead():
    """The board with the web page. On its own, or with a second board that follows it."""
    from web import Web
    far = {k: 0.0 for k in cfg.FAR_WHEELS}      # speeds for wheels on the other board
    pulse = [None]                              # and the pulse for its servo
    said = [0.0] * 256                          # the phone's angle in each of the last messages

    def motor(k, v):
        if k in motors:
            motors[k](v)
        else:
            far[k] = v

    own = {}                                    # with a servo on each board: this board's own, played as late as the other one

    def servo(s, us):
        if s not in servos:
            pulse[0] = us
        elif cfg.FAR_SERVO is None:
            servos[s](us)
        else:
            own[s] = us                         # kept: the last one counts until there is a new one

    motion = Motion(cfg, motor, servo, load())
    ip = hotspot()
    link = None
    if cfg.TWO_BOARDS:
        from link import Link, Player
        link = Link(cfg.LINK_PORT, cfg.PARTNER)
        play = Player(cfg.PLAY_MS)
        if cfg.FAR_SERVO is not None:
            def hand():
                for s in own:
                    servos[s](play.at(time.ticks_ms()))
            hands[0] = hand
    web = Web(motion, clock, save)
    if uart:
        from radar import Scan, Tune
        motion.scan, tune = Scan(cfg), Tune(Buzzer(cfg.BUZZER))
    await asyncio.start_server(web.serve, "0.0.0.0", 80)
    task = brain(web)                     # kept in a name, or it could be thrown away
    print("bot00 demo ready: Wi-Fi", cfg.WIFI_NAME, " http://%s" % ip)
    last = time.ticks_ms()
    while True:
        now = time.ticks_ms()
        t = now / 1000
        if link:
            motion.whole = link.alive(t, cfg.LINK_MS)
            if cfg.FAR_SERVO is not None:       # both servos turn one phone: never run ahead of the other board
                hold = None if link.alive(t, cfg.FLIP_MS) else motion.angle if link.echo is None else said[link.echo]
                if hold is not None and motion.hold is None:       # just lost: drop what is not played yet and wait where the other one stopped
                    play.drop()
                    motion.angle, motion.speed = hold, 0.0
                motion.hold = hold
        motion.tick(t, time.ticks_diff(now, last) / 1000)
        if uart:
            b = uart.read()
            if b:
                motion.scan.radar.feed(b, t)
            notes = motion.scan.tick(t, any(motion.now.values()))
            if notes:
                tune.play(notes)
            tune.tick(t)
        for s in own:
            play.add(now, own[s])
        if link:
            said[link.lead(far[cfg.FAR_WHEELS[0]], far[cfg.FAR_WHEELS[1]], pulse[0], t, now & 65535)] = motion.angle
        last = beat[0] = now
        await asyncio.sleep_ms(20)


async def follow():
    """The second CyberBrick board: joins the leading board's Wi-Fi and does what it says."""
    from link import LEADER, Link, Player
    w = network.WLAN(network.STA_IF)
    w.active(True)
    try:
        w.config(pm=network.WLAN.PM_NONE)     # no radio naps: quicker answers
    except (AttributeError, ValueError):
        pass
    link, tried = None, None
    while True:
        now = time.ticks_ms()
        t = now / 1000
        if not w.isconnected():
            all_off()
            link = None
            if tried is None or time.ticks_diff(now, tried) > 8000:
                tried = now
                try:
                    w.disconnect()
                    w.connect(cfg.WIFI_NAME, cfg.WIFI_PASSWORD)
                except OSError as e:
                    print("wifi:", e)
        else:
            if link is None:
                link = Link(cfg.LINK_PORT, cfg.ROLE, LEADER)
                link.play = Player(cfg.PLAY_MS)
                for s in servos.values():       # out of touch it keeps the last position: letting go would drop the phone
                    hands[0] = lambda s=s, play=link.play: s(play.at(time.ticks_ms())) if play.path else None
                print(cfg.ROLE, "board linked")
            a, b = link.follow(t, time.ticks_ms)
            ok = link.alive(t, cfg.LINK_MS)
            motors[cfg.FAR_WHEELS[0]](a if ok else 0)
            motors[cfg.FAR_WHEELS[1]](b if ok else 0)
        beat[0] = now
        await asyncio.sleep_ms(20)


timer = machine.Timer(0) if ESP else machine.Timer()
timer.init(period=20, mode=machine.Timer.PERIODIC, callback=guard)
try:
    asyncio.run(lead() if cfg.LEADS else follow())
finally:
    all_off()
    timer.deinit()
