"""Run inside the isolated lab: docker exec -i masqueeze-sim python - < simulate.py."""

import asyncio
import os
import struct
import sys
import time
from pathlib import Path

from aioslimproto.models import RemoteCode
from PIL import Image


async def main():
    if os.environ.get("BOOM_SIMULATOR") != "1" or not Path("/music/vfd.flac").exists():
        raise SystemExit("Use the isolated container created by lab-sim.sh")
    reader, writer = await asyncio.open_connection("127.0.0.1", 3483)

    def send(op, payload):
        writer.write(op + struct.pack("!I", len(payload)) + payload)

    def stat(event):
        status = struct.pack(
            "!BBBLLLLHLLLLHLL",
            0,
            0,
            0,
            1048576,
            65536,
            0,
            65536,
            90,
            int(time.monotonic() * 1000) & 0xFFFFFFFF,
            1048576,
            131072,
            0,
            0,
            0,
            0,
        )
        send(b"STAT", event + status)

    frames = []
    stream = asyncio.Future()

    async def receive():
        while True:
            size = int.from_bytes(await reader.readexactly(2))
            frame = await reader.readexactly(size)
            op, data = frame[:4], frame[4:]
            if op == b"grfe":
                assert len(data) == 644
                frames.append(
                    Image.frombytes("1", (32, 160), data[4:]).transpose(
                        Image.Transpose.TRANSPOSE
                    )
                )
            if op == b"strm" and data[:1] == b"t":
                stat(b"STMt")
            if op == b"strm" and data[:1] == b"s" and not stream.done():
                stream.set_result(data)

    send(b"HELO", bytes.fromhex("0a01020000000001") + bytes(28))
    task = asyncio.create_task(receive())
    try:
        await asyncio.sleep(1)
        # Use raw Front_Panel.ir codes independently of the implementation.
        for key in [0x2000D, 0x1005B, 0x2000E, 0x1005B, 0x1005B, 0x2000E, 0x20012]:
            stamp = int(time.monotonic() * 1000) & 0xFFFFFFFF
            if key >> 16 == 2:
                send(b"BUTN", struct.pack("!II", stamp, key - 0x10000))
            send(b"BUTN", struct.pack("!II", stamp + 1, key))
            await asyncio.sleep(0.35)
            print(key, len(frames))
        data = await asyncio.wait_for(stream, 6)
        print("codec", data[2:7])
        assert data[2:3] == b"f"
        port = int.from_bytes(data[18:20])
        assert port == 8097
        audio, request = await asyncio.open_connection("127.0.0.1", port)
        request.write(data[24:])
        stat(b"STMc")
        headers = await asyncio.wait_for(audio.readuntil(b"\r\n\r\n"), 10)
        print(headers.splitlines()[0])
        send(b"RESP", headers)
        assert await audio.readexactly(4) == b"fLaC"
        stat(b"STMl")
        await asyncio.sleep(0.3)
        stat(b"STMs")
        await asyncio.sleep(0.4)
        send(b"IR  ", struct.pack("!IBBI", 10000, 1, 32, RemoteCode.RIGHT))
        await asyncio.sleep(0.5)
        print("Received FLAC and", len(frames), "display frames")
        if "--decode" in sys.argv:
            decoder = await asyncio.create_subprocess_exec(
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                "pipe:0",
                "-ar",
                "44100",
                "-ac",
                "2",
                "-f",
                "s16le",
                "pipe:1",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
            )
            body = await asyncio.wait_for(audio.read(), 90)
            pcm, _ = await decoder.communicate(b"fLaC" + body)
            print("Decoded stereo frames:", len(pcm) // 4)
            assert decoder.returncode == 0 and len(pcm) >= 59 * 44100 * 4
    finally:
        if frames:
            sheet = Image.new("1", (160, 34 * len(frames)))
            for i, image in enumerate(frames):
                sheet.paste(image, (0, i * 34))
            sheet.resize((480, sheet.height * 3), 0).save("/data/frames.png")
        writer.close()
        task.cancel()


asyncio.run(main())
