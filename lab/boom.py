"""Send one learned Boom remote command and capture the VFD with the GoPro."""

import argparse
import base64
import json
import os
import re
import subprocess
import struct
from pathlib import Path

root = Path(__file__).resolve().parent
KEYS = {
    "up": "Up Arrow",
    "down": "Down Arrow",
    "left": "Left Arrow",
    "right": "Right Arrow",
    "power": "On/Off",
    "play": "Play Button",
    "pause": "Pause",
    "sleep": "Sleep button",
    "volup": "Volume Up",
    "voldown": "Volume Down",
    "next": "Fast Forward",
    "previous": "Previous",
}


def tap(code):
    # UFO-R11 may begin recording mid-frame and capture multiple repeats.
    src = iter(base64.b64decode(code + "==="))
    pulses = bytearray()
    for ctrl in src:
        if ctrl < 32:
            pulses.extend(next(src) for _ in range(ctrl + 1))
        else:
            length = ctrl >> 5
            if length == 7:
                length += next(src)
            distance = ((ctrl & 31) << 8) + next(src) + 1
            for _ in range(length + 2):
                pulses.append(pulses[-distance])
    times = [v for (v,) in struct.iter_unpack("<H", pulses[: len(pulses) // 2 * 2])]
    for start in range(len(times) - 66):
        frame = times[start : start + 67]
        if not (8500 <= frame[0] <= 9500 and 4000 <= frame[1] <= 5000):
            continue
        if not all(350 <= duration <= 800 for duration in frame[2::2]):
            continue
        bits = int("".join(str(int(t > 1000)) for t in frame[3::2]), 2)
        if bits >> 16 == 0x7689 and ((bits >> 8) ^ bits) & 255 == 255:
            data = struct.pack("<67H", *frame)
            break
    else:
        raise ValueError("No complete Slim Devices remote command found")
    chunks = [data[i : i + 32] for i in range(0, len(data), 32)]
    encoded = b"".join(bytes([len(c) - 1]) + c for c in chunks)
    return base64.b64encode(encoded).decode()


def transmit(key):
    notes = Path(os.environ.get("BOOM_IR_NOTES", root / "AGENTS.md")).read_text()

    def field(name):
        return re.search(re.escape(name) + r": (\S+)", notes)[1]

    listen = key == "listen"
    client = "mosquitto_sub" if listen else "mosquitto_pub"
    args = (
        ["-C", "1", "-W", "10"]
        if listen
        else ["-q", "1", "-m", json.dumps({"ir_code_to_send": tap(field(KEYS[key]))})]
    )
    config = f"-u {field('Username')}\n-P {field('Password')}\n"
    subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-i",
            "--tmpfs",
            "/cfg",
            "-e",
            "XDG_CONFIG_HOME=/cfg",
            "eclipse-mosquitto:2",
            "sh",
            "-ec",
            'umask 077; cat > /cfg/$1; exec "$@"',
            "sh",
            client,
            "-h",
            field("Broker").split("/")[2].split(":")[0],
            "-t",
            field("Subscribe" if listen else "Publish").rstrip(","),
            *args,
        ],
        input=config.encode(),
        check=True,
        timeout=20,
    )


def capture(output):
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "avfoundation",
            "-framerate",
            "30",
            "-pixel_format",
            "uyvy422",
            "-i",
            "HERO9 Black:none",
            "-ss",
            "0.5",
            "-frames:v",
            "1",
            "-vf",
            "crop=900:220:560:510",
            "-q:v",
            "2",
            "-y",
            output,
        ],
        check=True,
        timeout=12,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=[*KEYS, "listen"], nargs="?")
    parser.add_argument("-o", "--output", type=Path, default=root / "display.jpg")
    options = parser.parse_args()
    if options.key:
        transmit(options.key)
    if options.key != "listen":
        capture(options.output)
