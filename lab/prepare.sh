#!/bin/sh
# Run from a checkout with sibling server and aioslimproto repositories.
set -eu
cd "$(dirname "$0")"
test -f ../../aioslimproto/aioslimproto/vfd.py
test -f ../../server/music_assistant/providers/squeezelite/vfd_fonts.py
mkdir -p music lab-fonts
if [ ! -f music/vfd.flac ]; then
    ffmpeg -v error -f lavfi -i 'sine=frequency=440:duration=60' -af volume=-30dB \
        -ar 44100 -ac 2 -metadata title='東京の夜 서울의 밤' -metadata artist='音楽 테스트' \
        -c:a flac music/vfd.flac
fi
if [ ! -f music/scroll.flac ]; then
    ffmpeg -v error -f lavfi -i 'anoisesrc=duration=45:color=pink:amplitude=0.004:sample_rate=48000:seed=32' \
        -f lavfi -i 'anoisesrc=duration=45:color=pink:amplitude=0.004:sample_rate=48000:seed=76' \
        -filter_complex '[0:a][1:a]amerge=inputs=2' -sample_fmt s32 -c:a flac \
        -metadata title='Midnight Signals — 東京の夜 — 서울의 밤 — Long Title Test' \
        -metadata artist='VFD Test' -metadata album_artist='VFD Test' music/scroll.flac
fi
docker run --rm -i -e PYTHONPATH=/local -v "$PWD/../../aioslimproto:/local:ro" \
    -v "$PWD/../../server/music_assistant/providers/squeezelite:/app/venv/lib/python3.14/site-packages/music_assistant/providers/squeezelite:ro" \
    -v "$PWD/lab-fonts:/assets" --entrypoint python ghcr.io/music-assistant/server:nightly - <<'PY'
import asyncio
from pathlib import Path
import aiohttp
from music_assistant.providers.squeezelite import vfd_fonts

async def main():
    async with aiohttp.ClientSession() as session:
        for name in vfd_fonts.DIGESTS:
            await vfd_fonts._ensure(session, Path('/assets') / name)

asyncio.run(main())
PY
