"""Lets bot00's brain steer this body: the chip dials out to the brain's server and carries out its orders.
Plain asyncio and a small WebSocket client, so it runs on the chip and on a computer. Settings: brain_settings.py."""
try:
    import asyncio
except ImportError:                    # older MicroPython
    import uasyncio as asyncio
import binascii
import json
import os

TEXT, CLOSE, PING, PONG = 1, 8, 9, 10


def frame(kind, data):
    """One message to the server. What a client sends must be scrambled with four random bytes."""
    m = os.urandom(4)
    n = len(data)
    head = bytes([0x80 | kind, 0x80 | n]) if n < 126 else bytes([0x80 | kind, 0x80 | 126, n >> 8, n & 255])
    return head + m + bytes([b ^ m[i & 3] for i, b in enumerate(data)])


async def read_frame(r):
    a, b = await r.readexactly(2)
    n = b & 127
    if n == 126:
        n = int.from_bytes(await r.readexactly(2), "big")
    if n > 2048 or b & 128:
        raise OSError("bad frame")
    return a & 15, (await r.readexactly(n) if n else b"")


def path_of(m):
    """The brain's order as an order of the demo's own web page, so both share one set of limits."""
    d = m.get("do")
    if d == "go":
        return "/go", {k: float(m.get(k, 0)) for k in "frw"}
    if d == "flip":
        return "/flip", {"a": float(m["a"])}
    return ("/" + d, {}) if d in ("stop", "state") else (None, {})


async def talk(web, s):
    host, port, safe = s.BRAIN_HOST, getattr(s, "BRAIN_PORT", 443), getattr(s, "BRAIN_TLS", True)
    r, w = await (asyncio.open_connection(host, port, ssl=True, server_hostname=host) if safe else asyncio.open_connection(host, port))
    try:
        w.write(("GET /body?name=%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: %s\r\nX-Body-Key: %s\r\n\r\n"
                 % (getattr(s, "BODY_NAME", "bot00"), host, binascii.b2a_base64(os.urandom(16)).decode().strip(), s.BODY_KEY)).encode())
        await w.drain()
        top = await asyncio.wait_for(r.readline(), 15)
        if b" 101 " not in top:
            raise OSError("the brain said no: " + top.decode().strip())
        while await asyncio.wait_for(r.readline(), 15) not in (b"\r\n", b""):
            pass
        print("brain linked:", host)

        async def tell():
            while True:
                w.write(frame(TEXT, json.dumps({"state": {k: v for k, v in web.m.state().items() if k != "set"}}).encode()))
                await w.drain()
                await asyncio.sleep(1)

        t = asyncio.create_task(tell())
        try:
            while True:
                kind, data = await asyncio.wait_for(read_frame(r), 40)          # the server pings every 15 seconds
                if kind == PING:
                    w.write(frame(PONG, data))
                    await w.drain()
                elif kind == CLOSE:
                    return
                elif kind == TEXT:
                    try:
                        path, a = path_of(json.loads(data))
                        if path:
                            web.order(path, a)
                    except (ValueError, KeyError, TypeError, AttributeError) as e:
                        print("order:", repr(e))
        finally:
            t.cancel()
    finally:
        web.m.stop()                   # no brain, no moving
        w.close()


async def run(web, s, online=lambda: True):
    """For ever: dial in, stay linked, dial again. online() says if the home Wi-Fi is up."""
    wait = 2
    while True:
        if online():
            try:
                await talk(web, s)
                wait = 2
            except Exception as e:     # any network trouble: say it and try again
                print("brain:", repr(e))
                wait = min(60, wait * 2)
        await asyncio.sleep(wait)
