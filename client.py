# client.py - control the sweater from your laptop over WebSocket
# Setup:  pip install websockets
# Run:    python client.py ws://192.168.1.50/ws     (use the IP the board prints)

import asyncio
import json
import sys

import websockets

URL = sys.argv[1] if len(sys.argv) > 1 else "ws://sweater.local/ws"
N = 50


async def main():
    async with websockets.connect(URL) as ws:
        print("board state:", await ws.recv())

        # 1) simple commands
        await ws.send(json.dumps({"cmd": "mode", "name": "rainbow"}))
        print("reply:", await ws.recv())
        await asyncio.sleep(3)

        # 2) stream your own animation: two dots chasing, 30 frames/s for 5 s
        for step in range(150):
            px = ["000000"] * N
            px[step % N] = "ff0000"
            px[(step + N // 2) % N] = "00ff00"
            await ws.send(json.dumps({"cmd": "frame", "pixels": px}))
            await asyncio.sleep(1 / 30)

        # 3) back to random
        await ws.send(json.dumps({"cmd": "mode", "name": "random"}))
        print("reply:", await ws.recv())


asyncio.run(main())