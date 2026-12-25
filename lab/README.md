# Local Boom lab

For production testing use [the developer image instructions](../docs/masqueeze.md). These tools are for a separate development machine on a trusted LAN. They bind SlimProto and HTTP ports and can control real players. The Compose project is named `masqueeze`; if you have an existing copy of this lab running, use that copy or stop it first.

## Checkouts

Use Git, Docker Compose, Python 3.11+ and ffmpeg. Clone the repositories next to each other, then prepare the assets and fixtures:

```sh
git clone -b ma-squeezelite-browse https://github.com/Kezzsim/aioslimproto.git
git clone -b dev-squeezelite-browse https://github.com/Kezzsim/server.git
git clone https://github.com/Kezzsim/MA-SqueezeliteBrowse.git
cd MA-SqueezeliteBrowse/lab
sh prepare.sh
```

`prepare.sh` generates a quiet 60-second 44.1 kHz stereo tone with Japanese/Korean tags and a 45-second 24-bit, 48 kHz stereo noise fixture with a long title. It caches verified fonts locally. The commands below assume this directory. Use `sh` for the shell scripts. This lab mounts the Squeezelite provider and library over a nightly Python 3.14 image. A change in the nightly image's Python version or internal layout may require updating the paths in the scripts.

## Isolated test, no physical speakers

```sh
sh lab-sim.sh
docker logs masqueeze-sim
```

After the `Local files` scan reports the one test track, run:

```sh
docker exec -i masqueeze-sim python - --decode < simulate.py
docker exec masqueeze-sim cat /data/frames.png > frames.png
docker stop masqueeze-sim
docker network rm masqueeze-sim-net
```

The container uses temporary data and an internal Docker network. Internet-dependent providers may report failures. The simulated Boom sends HELO, raw wheel/button and IR packets. It opens My Music → Tracks, plays the track, opens details and decodes the stream. Expect a FLAC header, HTTP 200, 2,646,000 decoded stereo frames and a sheet of VFD images. This checks the server path; audible timing and real device controls need hardware.

## Physical lab

Start `sh switch.sh ma`. On first setup, open http://localhost:8095, enable Squeezelite, set the stream publish IP to the Mac's LAN address, and add Local files at `/music`. Check TCP/UDP 3483, TCP 9000 and the MA stream port 8097. Select the Mac's address on the player. `sh switch.sh lms` switches to Lyrion for comparison. The servers use separate data volumes. `docker compose restart ma` reloads code. `listener.py` holds fresh TCP connections for up to 25 seconds while a server starts. It cannot revive an existing closed connection or wake a sleeping player. `docker compose --profile reference down` stops the lab without deleting volumes.

```sh
python slim.py
python slim.py status 0 1
python slim.py button arrow_left
SLIM_PLAYER='Radio Squeeze' python slim.py status 0 1
python sync-report.py --since 5m
```

The default target is the only connected Boom. Override with `SLIM_PLAYER` (name, model or MAC). The display clock follows `TZ` and `SLIMPROTO_CLOCK_FORMAT`. The lab uses New York and 12-hour time by default. Test the device's controls and check the queue before playing. During playback use Right → Up → Right to select a visualization. Selecting Now Playing while stopped should show the queue. Press Sleep through the choices until Off after testing.

`python boom.py` captures a cropped still via macOS AVFoundation and the HERO9 Black webcam. `python boom.py --help` lists available buttons. To send IR, point `BOOM_IR_NOTES` at a **private, untracked file** containing `Broker: mqtt://HOST:1883`, `Username:`, `Password:`, `Subscribe:`, `Publish:` and the learned base64 pulses labeled as in `KEYS` in `boom.py`. The client uses port 1883 and non-retained QoS 1. The script extracts a complete Slim Devices frame from the learned signal. Never commit credentials, player addresses, private media or camera captures.

## Test suites

From the `aioslimproto` checkout run `uv run --no-project --with pytest-cov --with pytest-asyncio --with pytest-aiohttp --with pillow python -m pytest -q`. From the `server` checkout use its setup instructions including Squeezelite and Sendspin dependencies, then `PYTHONPATH="$PWD/../aioslimproto" .venv/bin/python -m pytest -q tests/providers/squeezelite` followed by `pre-commit run --all-files`. If the macOS native extension build cannot locate `cstddef`, use the active SDK's include directory via `SDKROOT=$(xcrun --show-sdk-path)` and `CPLUS_INCLUDE_PATH="$SDKROOT/usr/include/c++/v1"` during setup.
