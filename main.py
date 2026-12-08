# main.py - random colors on a WS2812B fairy string
# Board: Seeed XIAO ESP32-S3 running MicroPython
# Upload:  mpremote cp main.py :main.py + reset
# Runs automatically on every boot. Ctrl-C in the REPL stops it and blanks the lights.

import machine
import neopixel
import random
import sys
import time

# ---- escape hatch: press BOOT within 2 s after power-up/reset to skip this program ----
# (Holding BOOT *while* resetting puts the chip in flashing mode instead, so we
#  give a short window after boot rather than checking only at the first instant.)
boot_btn = machine.Pin(0, machine.Pin.IN, machine.Pin.PULL_UP)
for _ in range(20):                     # 20 x 0.1 s = 2 s
    if boot_btn.value() == 0:
        print("BOOT pressed, skipping main.py")
        sys.exit()
    time.sleep(0.1)

# ---- settings: change these to match your build ----
DATA_PIN   = 9      # XIAO pad "D10" = GPIO9 (data wire, through the 470 ohm resistor)
NUM_LEDS   = 50     # number of lights on the string
BRIGHTNESS = 0.25   # 0.0-1.0. Keep <= 0.25 while powered through the board's 5V pin
INTERVAL_S = 0.5    # seconds between color changes
# -----------------------------------------------------

strip = neopixel.NeoPixel(machine.Pin(DATA_PIN), NUM_LEDS)

# The XIAO's user LED on GPIO21 is a plain LED that lights when the pin is LOW.
# Drive it HIGH to keep it off. (No WS2812 on this board, unlike the S3-Zero.)
user_led = machine.Pin(21, machine.Pin.OUT, value=1)


def scale(color):
    """Apply the brightness cap to an (r, g, b) tuple."""
    return tuple(int(c * BRIGHTNESS) for c in color)


def random_color():
    """A vivid random color: one channel high, one random, one low.
    Pure random RGB tends to look washed-out and pale on LEDs."""
    hi, mid, lo = 255, random.randint(0, 255), random.randint(0, 40)
    channels = [hi, mid, lo]
    # shuffle the three channels so any hue can come out
    for i in (2, 1):
        j = random.randint(0, i)
        channels[i], channels[j] = channels[j], channels[i]
    return tuple(channels)


def clear():
    strip.fill((0, 0, 0))
    strip.write()


def main():
    print("Random colors on", NUM_LEDS, "LEDs, GPIO", DATA_PIN)
    try:
        while True:
            for i in range(NUM_LEDS):
                strip[i] = scale(random_color())
            strip.write()          # nothing changes on the string until write()
            time.sleep(INTERVAL_S)
    finally:
        clear()                    # runs on Ctrl-C *and* on any crash
        print("Stopped, lights off.")


main()