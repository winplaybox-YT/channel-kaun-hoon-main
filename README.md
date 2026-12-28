# channel-kaun-hoon-main

Public config and dry-render scripts for the Kaun Hoon Main mythology quiz
on @DigitalImmortals. Shorts run daily at 13:30 IST (08:00 UTC) from
2026-11-17, using the 1080×1920 `EpicBharatSaga` composition. Each A–D quiz
has one correct answer, revealed in the following post.

Requires Node 20+, Python 3.12, and ffmpeg/ffprobe. For narration, install the
free Kokoro dependencies (set `PYTHON` to the virtual environment interpreter
if needed):

```sh
python -m pip install kokoro-onnx==0.4.9 soundfile==0.13.1
npm ci && npm run private && npm run check && ./scripts/golden.sh
```

Golden compares render props, narration specs, quiz answers and metadata
byte-for-byte with pinned Remotion for posts 41–45. It renders frames 60–89
of #41 at full resolution using shared Kokoro audio and the same final
loudness normalization in both lanes. Reports go to `output/golden/`.
Use `./scripts/golden.sh --full --case kaun-hoon-main:41` to explicitly
compare every frame.

Shadow runs at the real schedule in dry mode. Nothing uploads to YouTube or
social networks. Private workflows need `WINPLAYBOX_PRIVATE_TOKEN`; local
installation also supports `GH_DISPATCH_TOKEN` or `gh auth token`.