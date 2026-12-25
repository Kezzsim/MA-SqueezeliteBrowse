#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker network inspect masqueeze-sim-net >/dev/null 2>&1 || docker network create --internal masqueeze-sim-net
docker run -d --rm --name masqueeze-sim --network masqueeze-sim-net --tmpfs /data \
  -e PYTHONPATH=/local -e TZ=America/New_York -e SLIMPROTO_FONT_DIR=/fonts -e BOOM_SIMULATOR=1 \
  -v "$PWD/../../aioslimproto:/local:ro" -v "$PWD/music/vfd.flac:/music/vfd.flac:ro" -v "$PWD/lab-fonts:/fonts:ro" \
  -v "$PWD/../../server/music_assistant/providers/squeezelite:/app/venv/lib/python3.14/site-packages/music_assistant/providers/squeezelite:ro" \
  --entrypoint sh ghcr.io/music-assistant/server:nightly -ec '
  echo "{\"providers\":{\"squeezelite\":{\"domain\":\"squeezelite\",\"instance_id\":\"squeezelite\",\"type\":\"player\",\"values\":{}},\"filesystem_local--test\":{\"domain\":\"filesystem_local\",\"instance_id\":\"filesystem_local--test\",\"type\":\"music\",\"values\":{},\"setup_data\":{\"path\":\"/music\",\"content_type\":\"music\"}}},\"core\":{\"streams\":{\"domain\":\"streams\",\"values\":{\"publish_ip\":\"127.0.0.1\"}}}}" > /data/settings.json
  exec mass --data-dir /data --cache-dir /data/.cache'
