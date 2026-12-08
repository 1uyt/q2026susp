# wifi_main.py - Wi-Fi + phone control page + WebSocket API, no libraries needed
# Board: Seeed XIAO ESP32-S3 (antenna attached!), MicroPython v1.29
# Install as the boot program:  mpremote cp config.py :config.py + cp wifi_main.py :main.py + reset
# Press BOOT within 2 s after reset to skip it and get a REPL.
#
# How it works: one tiny asyncio server on port 80.
#   GET /           -> a control page for your phone
#   GET /ws         -> upgrades to a WebSocket; send JSON commands, get state broadcasts back
# The WebSocket protocol (handshake + framing) is implemented below in ~60 lines.

import machine
import sys
import time

# ---- escape hatch: press BOOT within 2 s after power-up/reset to skip this program ----
_boot = machine.Pin(0, machine.Pin.IN, machine.Pin.PULL_UP)
for _ in range(20):
    if _boot.value() == 0:
        print("BOOT pressed, skipping main.py")
        sys.exit()
    time.sleep(0.1)

import asyncio
import binascii
import hashlib
import json
import network
import neopixel
import random

import config

# ---- hardware ----
DATA_PIN       = 9     # XIAO pad "D10" = GPIO9
NUM_LEDS       = 50
MAX_BRIGHTNESS = 0.4   # hard cap: the LEDs are powered through the board's USB
PORT           = 80

strip = neopixel.NeoPixel(machine.Pin(DATA_PIN), NUM_LEDS)
machine.Pin(21, machine.Pin.OUT, value=1)   # XIAO user LED off (it lights when LOW)

MODES = ("off", "solid", "random", "rainbow", "frame")
state = {"mode": "random", "color": "ff3000", "brightness": 0.25}
frame = [(0, 0, 0)] * NUM_LEDS      # pixels streamed by a client in "frame" mode
clients = set()                     # open WebSocket connections


# ================================================================ Wi-Fi
def connect_wifi():
    """Join the network in config.py; if that fails, broadcast our own hotspot."""
    network.hostname(config.HOSTNAME)
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    if not sta.isconnected():
        print("Connecting to", config.WIFI_SSID, "...")
        sta.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
        for _ in range(60):                     # wait up to ~15 s
            if sta.isconnected():
                break
            time.sleep(0.25)
    if sta.isconnected():
        ip = sta.ifconfig()[0]
        print("Wi-Fi OK  ->  http://%s/" % ip)
        return ip

    print("Wi-Fi failed, starting hotspot", config.AP_SSID)
    sta.active(False)
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(essid=config.AP_SSID, password=config.AP_PASSWORD,
              authmode=network.AUTH_WPA2_PSK)
    ip = ap.ifconfig()[0]
    print("Join Wi-Fi '%s', then open http://%s/" % (config.AP_SSID, ip))
    return ip


# ================================================================ minimal WebSocket
WS_GUID = b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"   # fixed by the WebSocket spec (RFC 6455)


class WebSocket:
    def __init__(self, reader, writer):
        self.r = reader
        self.w = writer

    async def recv(self):
        """Return the next text (str) or binary (bytes) message. Raises OSError when closed."""
        while True:
            b1, b2 = await self.r.readexactly(2)
            opcode = b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = int.from_bytes(await self.r.readexactly(2), "big")
            elif n == 127:
                n = int.from_bytes(await self.r.readexactly(8), "big")
            mask = await self.r.readexactly(4) if b2 & 0x80 else b"\x00\x00\x00\x00"
            data = bytearray(await self.r.readexactly(n))
            for i in range(n):                   # clients always mask their frames
                data[i] ^= mask[i & 3]
            if opcode == 0x8:                    # close
                raise OSError("websocket closed")
            if opcode == 0x9:                    # ping -> pong
                await self._send(0xA, data)
                continue
            if opcode == 0x1:                    # text
                return data.decode()
            if opcode == 0x2:                    # binary
                return bytes(data)
            # pong / continuation frames: ignore

    async def send(self, text):
        await self._send(0x1, text.encode())

    async def _send(self, opcode, payload):
        n = len(payload)
        if n < 126:
            header = bytes((0x80 | opcode, n))
        elif n < 65536:
            header = bytes((0x80 | opcode, 126)) + n.to_bytes(2, "big")
        else:
            header = bytes((0x80 | opcode, 127)) + n.to_bytes(8, "big")
        self.w.write(header + payload)           # server frames are not masked
        await self.w.drain()


async def read_request(reader):
    """Read an HTTP request line + headers. Returns (path, {header: value})."""
    line = (await reader.readline()).decode()
    parts = line.split(" ")
    path = parts[1] if len(parts) > 1 else "/"
    headers = {}
    while True:
        h = await reader.readline()
        if not h or h == b"\r\n":
            break
        k, _, v = h.decode().partition(":")
        headers[k.strip().lower()] = v.strip()
    return path, headers


async def accept_websocket(reader, writer, headers):
    key = headers["sec-websocket-key"].encode()
    accept = binascii.b2a_base64(hashlib.sha1(key + WS_GUID).digest()).strip()
    writer.write(b"HTTP/1.1 101 Switching Protocols\r\n"
                 b"Upgrade: websocket\r\nConnection: Upgrade\r\n"
                 b"Sec-WebSocket-Accept: " + accept + b"\r\n\r\n")
    await writer.drain()
    return WebSocket(reader, writer)


# ================================================================ colors
def hex_to_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def scale(rgb, b):
    return (int(rgb[0] * b), int(rgb[1] * b), int(rgb[2] * b))


def wheel(p):
    """0-255 -> a color around the rainbow."""
    p &= 255
    if p < 85:
        return (255 - p * 3, p * 3, 0)
    if p < 170:
        p -= 85
        return (0, 255 - p * 3, p * 3)
    p -= 170
    return (p * 3, 0, 255 - p * 3)


def random_color():
    c = [255, random.randint(0, 255), random.randint(0, 40)]
    for i in (2, 1):
        j = random.randint(0, i)
        c[i], c[j] = c[j], c[i]
    return tuple(c)


# ================================================================ animation
async def animate():
    t = 0
    while True:
        mode = state["mode"]
        b = min(state["brightness"], MAX_BRIGHTNESS)
        delay = 30
        if mode == "off":
            strip.fill((0, 0, 0))
            delay = 200
        elif mode == "solid":
            strip.fill(scale(hex_to_rgb(state["color"]), b))
            delay = 100
        elif mode == "random":
            if t % 15 == 0:                      # new colors about twice a second
                for i in range(NUM_LEDS):
                    strip[i] = scale(random_color(), b)
        elif mode == "rainbow":
            for i in range(NUM_LEDS):
                strip[i] = scale(wheel(i * 256 // NUM_LEDS + t), b)
            delay = 20
        elif mode == "frame":
            for i in range(NUM_LEDS):
                strip[i] = scale(frame[i], b)
        strip.write()
        t += 1
        await asyncio.sleep_ms(delay)            # yields so the server can run


# ================================================================ commands
def apply(cmd):
    """Apply one JSON command. Returns True if state changed (worth broadcasting)."""
    global frame
    c = cmd.get("cmd")
    if c == "mode" and cmd.get("name") in MODES:
        state["mode"] = cmd["name"]
    elif c == "color":
        state["color"] = cmd["hex"].lstrip("#")[:6]
        state["mode"] = "solid"
    elif c == "brightness":
        state["brightness"] = max(0.0, min(1.0, float(cmd["value"])))
    elif c == "frame":                           # {"cmd":"frame","pixels":["ff0000",...]}
        px = cmd["pixels"]
        frame = [hex_to_rgb(px[i]) if i < len(px) else (0, 0, 0) for i in range(NUM_LEDS)]
        state["mode"] = "frame"
        return False                             # don't echo every streamed frame
    else:
        raise ValueError("unknown command")
    return True


async def broadcast():
    msg = json.dumps(state)
    for ws in list(clients):
        try:
            await ws.send(msg)
        except Exception:
            clients.discard(ws)


async def ws_session(ws):
    clients.add(ws)
    print("client connected")
    try:
        await ws.send(json.dumps(state))
        while True:
            msg = await ws.recv()
            try:
                changed = apply(json.loads(msg))
            except (ValueError, KeyError, TypeError) as e:
                await ws.send(json.dumps({"error": "bad command: %s" % e}))
                continue
            if changed:
                await broadcast()                 # keep every open page in sync
    except Exception:
        pass
    finally:
        clients.discard(ws)
        print("client disconnected")


# ================================================================ HTTP + routing
PAGE = """<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sweater</title><style>
body{font-family:sans-serif;background:#111;color:#eee;max-width:420px;margin:auto;padding:16px}
button{font-size:18px;margin:4px;padding:10px 14px;border-radius:10px;border:0}
input[type=color]{width:100%;height:60px;border:0}input[type=range]{width:100%}
#s{color:#8c8}</style></head><body>
<h2>Sweater lights</h2><p id="s">connecting...</p>
<div><button onclick="m('random')">Random</button><button onclick="m('rainbow')">Rainbow</button>
<button onclick="m('off')">Off</button></div>
<p>Color</p><input type="color" id="c" value="#ff3000" oninput="send({cmd:'color',hex:this.value})">
<p>Brightness</p><input type="range" id="b" min="0" max="1" step="0.01" value="0.25"
 oninput="send({cmd:'brightness',value:this.value})">
<script>
let ws;
function connect(){
  ws=new WebSocket("ws://"+location.host+"/ws");
  ws.onopen=()=>s.textContent="connected";
  ws.onclose=()=>{s.textContent="reconnecting...";setTimeout(connect,1000)};
  ws.onmessage=e=>{const st=JSON.parse(e.data);
    if(st.error){s.textContent=st.error;return}
    s.textContent="mode: "+st.mode;b.value=st.brightness;c.value="#"+st.color};
}
function send(o){if(ws&&ws.readyState==1)ws.send(JSON.stringify(o))}
function m(n){send({cmd:'mode',name:n})}
connect();
</script></body></html>"""


async def handle_connection(reader, writer):
    try:
        path, headers = await read_request(reader)
        if headers.get("upgrade", "").lower() == "websocket":
            ws = await accept_websocket(reader, writer, headers)
            await ws_session(ws)
        elif path == "/":
            body = PAGE.encode()
            writer.write(("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n"
                          "Content-Length: %d\r\nConnection: close\r\n\r\n" % len(body)).encode())
            writer.write(body)
            await writer.drain()
        elif path == "/state":
            body = json.dumps(state).encode()
            writer.write(("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                          "Content-Length: %d\r\nConnection: close\r\n\r\n" % len(body)).encode())
            writer.write(body)
            await writer.drain()
        else:
            writer.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            await writer.drain()
    except Exception as e:
        print("connection error:", e)
    finally:
        writer.close()
        await writer.wait_closed()


async def main():
    connect_wifi()
    asyncio.create_task(animate())
    await asyncio.start_server(handle_connection, "0.0.0.0", PORT)
    print("Server running on port", PORT)
    while True:
        await asyncio.sleep(3600)


try:
    asyncio.run(main())
finally:
    strip.fill((0, 0, 0))
    strip.write()