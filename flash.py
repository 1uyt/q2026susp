"""flash.py - flash MicroPython to a XIAO ESP32-S3 and upload main.py, finding the COM port automatically.

Usage (from the folder with main.py):
    python flash.py
    python flash.py --firmware C:\\path\\to\\other.bin --main other_main.py
    python flash.py --erase          # wipe the whole chip first (also clears old files)
    python flash.py --skip-flash     # only upload main.py and reset

Needs:  pip install esptool mpremote   (pyserial comes with esptool)
"""

import argparse
import subprocess
import sys
import time

from serial.tools import list_ports

DEFAULT_FIRMWARE = r"SEEED_XIAO_ESP32S3-20260824-v1.29.0.bin"
DEFAULT_MAIN = "main.py"

# USB vendor IDs: Espressif (chip's built-in USB, and MicroPython's) and Seeed
KNOWN_VIDS = {0x303A, 0x2886}


def candidate_ports():
    return [p for p in list_ports.comports() if p.vid in KNOWN_VIDS]


def find_port(timeout=20.0, label="board"):
    """Wait until exactly one ESP32/XIAO serial port is present and return its name."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        found = candidate_ports()
        if len(found) == 1:
            p = found[0]
            print(f"  found {label} on {p.device} ({p.description})")
            return p.device
        if len(found) > 1:
            print("More than one ESP32 board is plugged in:")
            for i, p in enumerate(found):
                print(f"  [{i}] {p.device}  {p.description}")
            choice = input("Which one? ")
            return found[int(choice)].device
        time.sleep(0.5)

    # Nothing matched by vendor ID: fall back to listing every port
    allp = list(list_ports.comports())
    if len(allp) == 1:
        print(f"  using the only serial port, {allp[0].device} ({allp[0].description})")
        return allp[0].device
    if not allp:
        sys.exit(f"No serial ports found while waiting for the {label}. Is the cable a data cable? "
                 "Try: hold BOOT, tap RESET, release BOOT, then rerun.")
    print(f"Couldn't identify the {label} automatically. Ports:")
    for i, p in enumerate(allp):
        print(f"  [{i}] {p.device}  {p.description}  vid={p.vid} pid={p.pid}")
    return allp[int(input("Which one? "))].device


def run(cmd):
    print("> " + " ".join(cmd))
    result = subprocess.run(cmd)
    if result.returncode != 0:
        sys.exit(f"Command failed (exit code {result.returncode}).")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--firmware", default=DEFAULT_FIRMWARE)
    ap.add_argument("--main", default=DEFAULT_MAIN, help="local file to upload as :main.py")
    ap.add_argument("--erase", action="store_true", help="erase the whole flash before writing")
    ap.add_argument("--skip-flash", action="store_true", help="don't flash firmware, just upload main.py")
    args = ap.parse_args()

    py = sys.executable

    if not args.skip_flash:
        print("1) Looking for the board...")
        port = find_port(label="board")
        cmd = [py, "-m", "esptool", "--chip", "esp32s3", "--port", port,
               "--after", "hard_reset", "write_flash"]
        if args.erase:
            cmd.append("--erase-all")
        cmd += ["0", args.firmware]
        print("2) Flashing firmware (board resets automatically when done)...")
        run(cmd)

        # After the reset the board re-enumerates as MicroPython's USB port,
        # often under a different COM number. Give it a moment, then look again.
        print("3) Waiting for MicroPython to come up...")
        time.sleep(3)

    port = find_port(label="MicroPython")
    time.sleep(1)  # let the REPL finish booting

    print(f"4) Uploading {args.main} and resetting...")
    run([py, "-m", "mpremote", "connect", port, "cp", args.main, ":main.py", "+", "reset"])

    print("Done. main.py starts on its own after the reset.")


if __name__ == "__main__":
    main()
