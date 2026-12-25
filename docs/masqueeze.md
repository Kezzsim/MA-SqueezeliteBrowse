# MASQUEEZE checkpoint · 24 December 2026

This branch builds on Jeff Lawrence's Squeezelite browsing fork. The test bench is a Squeezebox Boom and a Squeezebox Radio. Both connect to Music Assistant's Squeezelite provider; a Sendspin bridge for each player allows grouped playback.

## Test on an existing Docker Compose server

Use the **developer image** `ghcr.io/music-assistant/server:dev` or the equivalent developer app. If `lawrence-jeff/server@dev-squeezelite-browse` is already working, change just the `SERVER_REPO` line under the existing service's `environment` mapping:

```yaml
environment:
  SERVER_REPO: "Kezzsim/server@dev-squeezelite-browse"
```

Keep your existing volumes, networking, timezone and other environment variables. Leave any separate provider override for Squeezelite unset. No frontend fork, local source mounts, patches, lab listener or second repository setting is needed. A stable or nightly image by itself does not process `SERVER_REPO`.

1. Stop the MA service and take a consistent backup of its **entire `/data` volume** and Compose configuration. Prefer a clone of the data for testing. This is development code; a different MA build can migrate stored data. Never share a writable data volume between two servers.
2. Edit the line above. From the Compose directory run `docker compose up -d --force-recreate <service>` and `docker compose logs -f <service>`, replacing `<service>` with your MA service name. A restart alone does not apply changed environment variables. Allow several minutes for the GitHub and Python installs. Only one LMS/MA instance should serve the players' address on 3483 TCP/UDP and 9000 TCP.
3. Check the startup log for `Kezzsim/server`, `Kezzsim/aioslimproto`, `Server installation complete` and the Squeezelite provider. Open your normal MA URL on port 8095. Use the existing account; first-time setup applies only to fresh data. Confirm the stream publish IP is reachable from both speakers. The lab uses port 8097 for the audio server.
4. In **Settings → Players**, inspect each player's Squeezelite and Sendspin protocols. Check advanced options for the display and visualization. Existing explicit settings win; for the Boom enable the display and choose Play for track selection if an older configuration disabled them. Verify the idle clock, then play locally before grouping.

**Rollback:** stop the test instance and restore `SERVER_REPO: "lawrence-jeff/server@dev-squeezelite-browse"` (or your original pinned revision). Restore the pre-test volume if the data changed incompatibly, then recreate the service. With separate test data, reconnect the original volume. Never run `down -v` against production data.

### Optional environment settings

These are the bench choices. Pick your own IANA timezone. The branch alone loads the code; the 48 kHz limit below reproduces a specific workaround used on the bench.

```yaml
  TZ: America/New_York
  SLIMPROTO_CLOCK_FORMAT: "12h"
  SLIMPROTO_SENDSPIN_16BIT_RATES: "48000"
  SLIMPROTO_LOG_TIMING: "1"
```

- The clock uses the container's timezone and defaults to 24 hours. A container on UTC will show UTC.
- The server has no hard-coded rate cap on bit depth. The optional rate list limits hardware **Sendspin bridges** to 16 bits at the listed rates when supported. Native playback keeps its own settings. An output underrun can also retry a 24-bit FLAC bridge stream at 16 bits for that stream. A 16-bit stream loses precision from a 24-bit source even with lossless FLAC encoding.
- Timing logs report estimates against Sendspin's timeline. Disable `SLIMPROTO_LOG_TIMING` after testing to reduce logging.
- When a supported VFD first connects, MA downloads the appropriate three bitmap files from [LMS Graphics](https://github.com/LMS-Community/slimserver/tree/5f239104a929e2f0d79482247b92f339e7c962f2/Graphics) and the regular Japanese [Noto Sans CJK](https://github.com/notofonts/noto-cjk/tree/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans) font from `raw.githubusercontent.com`. These are checked against SHA-256 digests and cached in the MA cache under `squeezelite-vfd/`. Allow about 17 MB. Playback does not wait. If unavailable the display falls back to DejaVu and CJK coverage may be lost. Set `SLIMPROTO_FONT_DIR` to a mounted local directory for offline use, or an empty string to disable downloads. Remove a stale lab `/fonts` override if that mount is absent. See [LMS licensing](https://github.com/LMS-Community/slimserver/blob/5f239104a929e2f0d79482247b92f339e7c962f2/License.txt) and [Noto OFL](https://github.com/notofonts/noto-cjk/blob/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/LICENSE). Fonts and firmware are excluded from this repository.

## Reproducible revisions and commit order

All three forks share the annotated Git tag `masqueeze-2026-12-24`. To resume on a new feature branch from this point, run `git fetch origin --tags` and `git switch -c next-vfd-test masqueeze-2026-12-24` in each clean checkout. The tag marks a development checkpoint, not an upstream release.

| Repository | Branch | Checkpoint |
| --- | --- | --- |
| [Kezzsim/aioslimproto](https://github.com/Kezzsim/aioslimproto) | `ma-squeezelite-browse` | [8c19b78](https://github.com/Kezzsim/aioslimproto/commit/8c19b784c6509681e7befd71a743d192955320d3) |
| [Kezzsim/server](https://github.com/Kezzsim/server) | `dev-squeezelite-browse` | [3f76604](https://github.com/Kezzsim/server/commit/3f766042e766d54885ad0060438fababa8c389e1) |
| [Kezzsim/MA-SqueezeliteBrowse](https://github.com/Kezzsim/MA-SqueezeliteBrowse) | `main` | [lab tools](https://github.com/Kezzsim/MA-SqueezeliteBrowse/commit/425d607) and this document |

For a repeatable source checkout use `SERVER_REPO: "Kezzsim/server@3f766042e766d54885ad0060438fababa8c389e1"`. The branch form follows new pushes at startup. Base images and other upstream dependencies can still change.

Library: `d0fc3cc` CLI address parsing → `4785da7` hardware codes and capabilities → `47e8f42` rendering/scrolling/meters → `8c19b78` host-supplied font cache. Server: `b1559abad` FLAC preroll → `78dd177bf` bridge buffering and fallback → `96224f28c` library pin → `57c688e9b` sync commands → `dbbd1594f` menu and hardware controls → `3f766042e` first-use fonts. These are logical commits assembled from the development session. For future protocol changes push the library first, update its full SHA in the Squeezelite manifest, regenerate `requirements_all.txt` with `python -m scripts.gen_requirements_all` from the server development environment and commit both files together.

## Resume work

Start with [the lab instructions](../lab/README.md). For the existing Mac workspace the original `LAB.md` and hardware notes remain local. Keep credentials, addresses, captures and user library data out of Git. Avoid starting another lab over the active one.

**First experiment:** repeat `44.1 kHz → 48 kHz → 44.1 kHz` on the same playing group. Compare a cold group start to an immediate replacement and to stop-then-play. Record HTTP claim, preroll, `STMl`, clock mapping and actual start on the Radio. See `sendspin_bridge.py` (`_start_session`, `_decide_start`, `_on_status`, `_recover`), `bridge_sync.py` and `bridge_flac.py`. Separate a late HTTP request from a buffer underrun. Run the same test on wired networking if available. Avoid switching to higher-bandwidth PCM on a network timing failure.

| Area | Verified | Remaining acceptance work |
| --- | --- | --- |
| Clock and brightness | Physical Boom local clock, standby, sensor mode and volume bar | User-selectable formats, font sizes, brightness and persistent display preferences; compare exact positions with LMS. |
| Text | Physical Japanese/Korean metadata, mixed-script title and native wrapping | Long artist lines, more scripts, CJK sizing, missing-font fallback, low-revision firmware. |
| Browsing | Boom wheel, IR, My Music → Artists first, stopped queue, index playback and current-track details through the Radio handler | Compare large libraries, search input, full context/queue actions, long-press presets, album/playlist navigation, and empty or changing queues with the Radio. Verify physical Play from an already-playing group. |
| Visuals | Physical stereo VU, compact and full spectrum, text-only; menu via Right → Up → Right during playback | Progress, elapsed/remaining, clock modes, persistence and supported layouts on other displays. Avoid assuming Transporter features exist on Boom. |
| Solo audio | Physical Boom returned to native 24-bit/48 kHz after ungrouping | Longer music and buffer tests; independently verify Radio solo and lossless transitions. |
| Sendspin | Both reported 24-bit FLAC at 44.1 kHz. The 48 kHz stress test worked with the bridge-only 16-bit cap. | Full 24/48 on both, late Radio joins, seeks, rate switches, end-of-track recovery, long-run drift and acoustic measurements. First 44.1 kHz run in the final sequence had sampled median absolute timeline errors of 0.23 ms (Boom) and 0.08 ms (Radio); on return the Radio joined late and ranged up to 13.98 ms. These are device reports, not microphone measurements. |
| Other hardware and stretch goals | Classic/SB2 frame construction tested in software. A Classic registered as `squeezebox2` on the local lab at checkpoint time. | Verify the physical Classic clock, scrolling and controls before adding it to the pair. Test a real SB2 separately. Presence-driven VFD blanking, timed lyrics and larger groups remain open. |

The checkpoint ran 345 library tests (plus two expected failures) and 1,219 Squeezelite provider tests. Repository-wide spelling and mypy gates still fail. The developer image on Linux ARM64 installed the two public revisions, returned HTTP 200 with `status=running` and verified the seven assets and 644/1,284-byte display payloads. A separate clean developer container using these public revisions, a temporary data directory and one local audio fixture loaded Squeezelite, fetched its fonts, responded to front-panel navigation and delivered all 2,646,000 stereo frames of the 60-second FLAC. No source or font mounts were used in either test. Test upgrades against a copy of real data before replacing a working service.
