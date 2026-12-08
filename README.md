**Contents**
1. [What's in your kit](#whats-in-your-kit)
2. [Helpful Software](#helpful-software)
3. [Quick start: 2 minutes to lights](#quick-start-2-minutes-to-lights)
4. [How it's wired](#how-its-wired)
5. [Talk to your board](#talk-to-your-board)
6. [Code snippets](#code-snippets)
7. [Wi-Fi & phone control (attach the antenna!)](#wi-fi--phone-control-attach-the-antenna)
8. [Putting it on a sweater](#putting-it-on-a-sweater)
9. [Power & batteries](#power--batteries)
10. [The hackathon](#the-hackathon)
11. [Troubleshooting](#troubleshooting)
12. [Build another one (DIY soldering walkthrough)](#build-another-one-diy-soldering-walkthrough)
13. [Files in this gist](#files-in-this-gist) · [Reference links](#reference-links)

---

## What's in your kit

| Part | Notes |
|---|---|
| **Controller**: Seeed **XIAO ESP32-S3** | Wi-Fi + Bluetooth microcontroller, about the size of a thumbnail. Already flashed with **MicroPython** and running a random-color program. |
| **3-pin connector + resistor** | Soldered straight to the board: 5V, ground, and data (through a 470 Ω resistor). |
| **50-LED fairy light string** | WS2812B "NeoPixel"-style: every LED is individually addressable (`0`–`49`). Plugs into the connector. |
| **Wi-Fi antenna** (in the little container) | Not attached yet. **Attach it if you want Wi-Fi.** See [below](#attach-the-antenna). |
| Header pins (in the container) | Not needed today. Keep them for future projects. |

![The kit: XIAO ESP32-S3 with connector, antenna, and header pins](https://gist.githubusercontent.com/USER/GIST_ID/raw/01-kit.jpg)

---

## Helpful Software

**Bring:** a **laptop**, **a sweater** (or any garment you're happy to sew on), drinks and snacks to share (BYOB),
and optionally your own **USB-C power brick** and/or a **USB-C battery pack** so you can walk around lit up.

**Install on your laptop** (venue internet may be spotty, so do it at home):

1. **Python 3.10+**: <https://www.python.org/downloads/> (Windows: tick *"Add python.exe to PATH"*).
2. A few python tools:
   ```bash
   pip install mpremote esptool websockets
   ```
   `mpremote` talks to the board (upload files, open a Python prompt). `esptool` re-flashes firmware if you ever need to.
3. The lights work are neopixel dupes, see the sample code (import `neopixel`) but you can also use this import in your code.

---

## Quick start: 2 minutes to lights

1. Plug the light string into the 3-pin connector. It only fits one way, so don't force it.
2. Plug the board into USB-C power (wall brick, laptop, or battery).
3. The lights start showing random colors within a few seconds. 🎉

Now plug it into your **laptop** instead and continue below to make it do *your* thing. You will want python and helpful software.

---

## How it's wired

```
USB-C ──► XIAO ESP32-S3
  VUSB (5V) ─────────────────► LED string +5V
  GND       ─────────────────► LED string GND
  D10 (GPIO9) ──[ 470 Ω ]────► LED string DATA IN
```

| XIAO pad | MicroPython | What it does |
|---|---|---|
| `D10` | `machine.Pin(9)` | LED data (note: **D10 is GPIO 9**) |
| `VUSB` | n/a | 5V straight from USB, powers the LEDs |
| `GND` | n/a | ground |
| `B` button | `machine.Pin(0)` | BOOT button: press it within 2 s of reset to skip `main.py` |
| `R` button | n/a | reset |

Yes there are two *very tiny* buttons on your board.

The LEDs are powered *through the board's USB*, so keep brightness modest: **≤ 25–40 %**, and **avoid full power white light** on all 50.
At full power, 50 LEDs could pull about 3 A, more than a USB port wants to give.

---

## Talk to your board

Plug the board into your laptop. `mpremote` finds it automatically.

```bash
mpremote            # opens the Python prompt (REPL). Ctrl-C stops the running program; Ctrl-] exits
mpremote ls         # list files on the board
mpremote run my.py  # run a file from your laptop once, without saving it to the board
mpremote cp my.py :main.py + reset   # save as the boot program and restart
```

> **`main.py` runs automatically every time the board powers up.** That's how your sweater works without a laptop:
> save your finished program as `:main.py`.

Try this in the REPL. The first LED should turn red:

```python
import machine, neopixel
np = neopixel.NeoPixel(machine.Pin(9), 50)
np[0] = (60, 0, 0)    # (red, green, blue), each 0-255
np.write()            # nothing changes until you call write()
```

If two boards are plugged in, pick one: `mpremote connect COM7` (Windows) or `mpremote connect /dev/cu.usbmodem101` (Mac).

---

## Code snippets

Just for reference. Every snippet starts with:

```python
import machine, neopixel, time, random
N = 50
np = neopixel.NeoPixel(machine.Pin(9), N)
```

**Solid color**
```python
np.fill((0, 40, 0)); np.write()      # dim green
```

**Chase** (one dot running down the string)
```python
for step in range(500):
    np.fill((0, 0, 0))
    np[step % N] = (80, 0, 0)
    np.write()
    time.sleep_ms(30)
```

**Candy cane** (red/white stripes that crawl)
```python
for offset in range(300):
    for i in range(N):
        np[i] = (70, 0, 0) if ((i + offset) // 3) % 2 else (40, 40, 40)
    np.write()
    time.sleep_ms(80)
```

**Light only some LEDs** (handy once they're sewn into a shape)
```python
SHAPE = [10, 11, 12, 20]  # whichever you need for your shape
for i in SHAPE:
    np[i] = (60, 60, 60)

np.write()
```

** Blank the Line**
```
np.fill((0,0,0))
np.write()
```

---

## Wi-Fi & phone control (attach the antenna!)

### Attach the antenna

The XIAO ESP32-S3 has a tiny **U.FL antenna socket** (the little gold circle in the corner next to the "seeed studio" shield).
Without the antenna, Wi-Fi range is close to zero.

1. Line the antenna's round plug up over the socket.
2. Seat **one edge** of the plug on the socket first, then **press down gently on the other edge** until it clicks.
   (Seeed's tip: pushing the whole thing straight down is hard and tough on your fingers.)
3. To remove it later, pry up gently at the plug itself, never by pulling the cable.
4. The flat antenna has a sticky back. Tape it inside the sweater, away from metal and the battery.

### Run the Wi-Fi program

`wifi_main.py` joins Wi-Fi (or broadcasts its own hotspot), serves a **control page for your phone**
(mode buttons, color picker, brightness), and exposes a **WebSocket API** you can drive from code on your laptop.
No extra libraries are needed: the WebSocket handshake and framing are about 60 lines of plain MicroPython in the file, so read it and hack it.

1. Edit `config.py`: venue Wi-Fi name and password, and a **unique** `HOSTNAME` / `AP_SSID` (use your name).
   The ESP32 only sees **2.4 GHz** networks.
2. Copy the files to the board and watch it start:
   ```bash
   mpremote cp config.py :config.py + cp wifi_main.py :main.py + reset
   mpremote          # watch it print its address, e.g. http://192.168.1.50/
   ```
3. Open that address on your phone (same Wi-Fi). If the board can't join the network, it starts its **own hotspot**
   named after your `AP_SSID`: join it and open the address it prints (usually `http://192.168.4.1/`).

**WebSocket commands** (JSON over `ws://<board-ip>/ws`):

```js
{"cmd": "mode", "name": "random"}           // off | solid | random | rainbow | frame
{"cmd": "color", "hex": "ff0000"}
{"cmd": "brightness", "value": 0.3}
{"cmd": "frame", "pixels": ["ff0000", "00ff00", "..."]}   // one hex color per LED: stream your own animation
```

From your laptop: `pip install websockets`, then `python client.py ws://192.168.1.50/ws`.
It changes modes and streams a two-dot chase animation at 30 fps.

> **Can people control it from the internet?** Not directly: home and venue routers block incoming connections, and the board has
> no login or encryption, so don't port-forward it. For remote control, have the board connect *out* to a server you run
> (or an MQTT broker) and relay through that.
> Some venue/guest Wi-Fi blocks devices from talking to each other. If your phone can't reach the board,
> use the board's hotspot or your phone's personal hotspot.

---

## Putting it on a sweater
- Pin or sew **over** the write, not through it.
- **Strain relief:** pin or tape the cable to the sweater a few cm from the board, so a tug pulls on the fabric and not the solder joints.
- **Removable is good.** The string unplugs at the connector. Unplug and remove the electronics before washing.

---

## Power & batteries

- **Wall power:** any USB-C phone charger works (5V, 2 A or more is plenty).
- **Battery pack:** any USB-C power bank. Wear it in a pocket.
  - At ~25 % brightness, the whole sweater draws roughly 0.3–0.8 A, so a 5,000 mAh bank lasts several hours.
  - **Some power banks auto-shut-off** when the current draw is low. If yours turns off after ~30 s, raise the brightness a bit,
    or use a bank with an "always on" / low-current mode.

---

## The hackathon

1. **Grab a kit**, team up
2. **Brainstorm** (5-10 min). There's no "problem" to solve. Make a holiday sweater that delights you.
3. **Build for 45 minutes.** Code, sew, eggnog.
4. **Show & tell.** Each team shows what they made (~2 min).

---

## Troubleshooting

**Re-flashing MicroPython:** download `SEEED_XIAO_ESP32S3` firmware from
<https://micropython.org/download/SEEED_XIAO_ESP32S3/>, put the `.bin` next to `flash.py`, then:

Using the flash.py convenience script:
```bash
python flash.py --erase      # finds the COM port, flashes, uploads main.py, resets
```

Or manually: 
```
python -m esptool --chip esp32s3 write_flash 0 SEEED_XIAO_ESP32S3-<date>-v1.29.0.bin
mpremote cp main.py :main.py
mpremote reset
```

---

## Build another one (DIY soldering walkthrough)

Want a second sweater (or a gift)? Here's exactly how the kits were made.

**Parts:** Seeed XIAO ESP32-S3 · 3-pin JST-SM pigtail that mates with your light string's plug ·
470 Ω resistor (yellow-violet-brown-gold; anything 220–500 Ω works) · heat-shrink tubing · WS2812B 5V light string.

**Tools:** soldering iron · solder · flux pen · wire strippers · flush cutters · "helping hands" clamp · heat gun

> ⚠️ **Check your string's plug before soldering.** The middle wire is usually DATA, but which outer wire is +5V vs GND
> varies by manufacturer. Look for markings on the light string's plug or packaging. Swapping 5V and GND can kill the LEDs.

**1. The kit.** Board, antenna (disconnected, stored in the container), and spare header pins (not needed here).

![Kit](https://gist.githubusercontent.com/USER/GIST_ID/raw/01-kit.jpg)

**2. Strip the connector wires.** About 3–4 mm on the two outer wires. Strip **extra** on the middle **data** wire: that's where the resistor goes inline.

![Strip](https://gist.githubusercontent.com/USER/GIST_ID/raw/02-strip.jpg)

**3. Twist the resistor and the data wire together.** Wrap one resistor lead tightly around the stripped data wire. Resistors have no polarity, so either end works.

![Twist](https://gist.githubusercontent.com/USER/GIST_ID/raw/03-twist.jpg)

**4. Flux** the joint so solder flows instead of beading up.

![Flux](https://gist.githubusercontent.com/USER/GIST_ID/raw/04-flux.jpg)

**5. Solder.** Heat the joint with the iron and feed solder into the *joint*, not onto the iron tip.

![Solder](https://gist.githubusercontent.com/USER/GIST_ID/raw/05-solder.jpg)

**6. Trim** the excess twisted lead with flush cutters.

![Trim](https://gist.githubusercontent.com/USER/GIST_ID/raw/06-trim.jpg)

**7. Slide heat-shrink** over the joint *and* the resistor body, from the resistor's free end.

![Heat-shrink on](https://gist.githubusercontent.com/USER/GIST_ID/raw/07-heatshrink-slide.jpg)

**8. Heat** it until it shrinks snug. The resistor is now an insulated, inline part of the data wire.

![Heat](https://gist.githubusercontent.com/USER/GIST_ID/raw/08-heatshrink-heat.jpg)

**9. Insert into the board.** Push the wires through the holes from the back: **+5V → `VUSB`**, **GND → `GND`**, and the
**resistor lead → `D10`** (the closest GPIO; others work too, just change the pin in code). Bend each wire into a **U** so it clamps
the edge of the board and holds itself in place. Then flux.

![Insert](https://gist.githubusercontent.com/USER/GIST_ID/raw/09-board-insert.jpg)

**10. Solder, then trim** the leftover wire ends.

![Trim at board](https://gist.githubusercontent.com/USER/GIST_ID/raw/10-board-trim.jpg)

**11. Inspect.** Solder should have flowed **into the hole** and fully wet the pad. It doesn't need to cover the whole
hole, but it must make full contact with the pad and inside the hole. Dull, balled-up blobs mean reheat with more flux.

![Final](https://gist.githubusercontent.com/USER/GIST_ID/raw/11-board-final.jpg)

**12. Test.** Connect USB, flash MicroPython, reset, upload `main.py`, reset. Lights! (`python flash.py` does all of that.)

![Lights](https://gist.githubusercontent.com/USER/GIST_ID/raw/12-lights.jpg)

**Why the resistor?** It does nothing in normal operation (the LED's data input draws almost no current), but it limits
current if the data line is live while the LEDs are unpowered or something shorts, protecting the first LED and the GPIO.
It also damps "ringing" on the signal edges. See Adafruit's
[NeoPixel Best Practices](https://learn.adafruit.com/adafruit-neopixel-uberguide/best-practices).

---

## Files in this gist

| File | What it is | Where it runs |
|---|---|---|
| `main.py` | Random colors (what your board starts with). Includes the 2-second BOOT escape hatch. | board (`:main.py`) |
| `wifi_main.py` | Wi-Fi + phone control page + WebSocket API | board (as `:main.py`) |
| `config.py` | Wi-Fi name/password and unique hostname for `wifi_main.py` | board (`:config.py`) |
| `client.py` | Laptop-side WebSocket example (modes + streamed animation) | laptop |
| `flash.py` | One command: find the port, flash MicroPython, upload `main.py`, reset | laptop |

---

## Reference links

- MicroPython ESP32 quick reference: <https://docs.micropython.org/en/latest/esp32/quickref.html>
- `neopixel` module: <https://docs.micropython.org/en/latest/library/neopixel.html>
- `mpremote`: <https://docs.micropython.org/en/latest/reference/mpremote.html>
- Seeed XIAO ESP32-S3 wiki: <https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/>
- Microdot (web framework): <https://microdot.readthedocs.io/en/latest/>, WebSockets: <https://microdot.readthedocs.io/en/latest/extensions/websocket.html>
- Adafruit NeoPixel Überguide: <https://learn.adafruit.com/adafruit-neopixel-uberguide>

Happy Holidays 🎅