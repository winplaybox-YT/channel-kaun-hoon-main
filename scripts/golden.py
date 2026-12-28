import argparse
import math
import os
from pathlib import Path
import shutil
import subprocess
import time

from render import CHANNELS, REMOTION, ROOT, probe, qa_video, read, render, run, voiced_props, write
from voice import narrator

PRIVATE = ROOT / ".private"
LEGACY = PRIVATE / "remotion"
VERSIONS = read(ROOT / "versions.json")
SHA = VERSIONS["remotion-live"]
SUITE = {"kaun-hoon-main": range(41, 46)}
SAMPLES = {("kaun-hoon-main", 41): "60-89"}
TSX = ROOT / "node_modules" / ".bin" / "tsx"
META = ("title", "description", "tags", "caption", "madeForKids", "teaser")


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()


def legacy_checkout():
    PRIVATE.mkdir(exist_ok=True)
    source = Path(os.environ.get("LIVE_REPO_DIR", ROOT.parent / "Remotion")).resolve()
    if "LIVE_REPO_DIR" in os.environ and not source.is_dir():
        raise ValueError(f"legacy source checkout not found: {source}")
    if source.is_dir():
        if git("rev-parse", "HEAD", cwd=source) != SHA:
            raise ValueError(f"legacy source {source} must be at {SHA}")
    if not LEGACY.exists():
        if source.is_dir():
            run(["git", "clone", "--quiet", "--shared", "--no-checkout", source, LEGACY])
        else:
            run(["git", "init", "--quiet", LEGACY])
            run(["git", "fetch", "--quiet", "--depth=1", "https://github.com/Winplaybox/Remotion.git", SHA], LEGACY)
        run(["git", "checkout", "--quiet", "--detach", SHA], LEGACY)
    if git("rev-parse", "HEAD", cwd=LEGACY) != SHA or git("status", "--porcelain", "--untracked-files=no", cwd=LEGACY):
        raise ValueError(f"{LEGACY} must be an unmodified checkout at {SHA}")
    if not (LEGACY / "node_modules" / ".bin" / "remotion").exists():
        run(["npm", "ci", "--no-audit", "--no-fund"], LEGACY)
    print(f"Legacy reference: {SHA} ({LEGACY})", flush=True)


def bundles():
    old_bundle = PRIVATE / "legacy-bundle"
    new_bundle = PRIVATE / "channel-bundle"
    run([REMOTION, "bundle", "apps/studio/src/remotion/index.ts", "--out-dir", old_bundle, "--log=error"], LEGACY)
    run([REMOTION, "bundle", "src/index.tsx", "--out-dir", new_bundle, "--log=error"])
    return old_bundle, new_bundle


def ssim(old, new, stats, expected_frames):
    run(["ffmpeg", "-nostdin", "-v", "error", "-threads", "2", "-i", old, "-threads", "2", "-i", new,
         "-filter_complex_threads", "2", "-filter_complex", f"[0:v][1:v]ssim=stats_file={stats.name}:shortest=1",
         "-an", "-f", "null", "-"], stats.parent)
    scores = [float(line.split("All:")[1].split()[0]) for line in stats.read_text().splitlines()]
    if len(scores) != expected_frames or not scores or not all(math.isfinite(score) for score in scores):
        raise ValueError(f"invalid SSIM data: expected {expected_frames} frames, got {len(scores)}")
    return sum(scores) / len(scores), min(scores)


def metadata(path):
    value = read(path)
    value.setdefault("madeForKids", False)
    return {key: value[key] for key in META if key in value}


def prepare(channel, n):
    stem = f"post-{n:03d}"
    new_post = ROOT / "output" / channel / stem
    old_post = LEGACY / "output" / channel / stem
    out = ROOT / "output" / "golden" / channel / stem
    out.mkdir(parents=True, exist_ok=True)
    run([TSX, "scripts/post.ts", "--channel", channel, "--n", str(n), "--prepare"])
    date = read(new_post.with_suffix(".meta.json"))["publishAt"][:10]
    run(["node", "-r", "ts-node/register/transpile-only", "scripts/post.ts", "--channel", channel, "--n", str(n),
         "--date", date, "--slot", "0", "--dry"], LEGACY)
    for suffix in (".json", ".narration.json", ".meta.json"):
        if old_post.with_suffix(suffix).read_bytes() != new_post.with_suffix(suffix).read_bytes():
            raise ValueError(f"{channel} #{n}: legacy bytes differ in {suffix}")
    legacy_answer = subprocess.check_output(["node", "-r", "ts-node/register/transpile-only", "-e",
        'const cfg = require("./channels/channels.ts").CHANNELS[process.argv[1]]; const n = Number(process.argv[2]); '
        'process.stdout.write(JSON.stringify({ answer: cfg.answer(n), key: cfg.quiz.key(n) }, null, 2));',
        channel, str(n)], cwd=LEGACY)
    new_answer = new_post.with_suffix(".answer.json").read_bytes()
    if legacy_answer != new_answer:
        raise ValueError(f"{channel} #{n}: quiz answer bytes differ")
    (out / "post.answer.json").write_bytes(new_answer)
    old_meta = metadata(old_post.with_suffix(".meta.json"))
    new_meta = metadata(new_post.with_suffix(".meta.json"))
    if old_meta != new_meta:
        raise ValueError(f"{channel} #{n}: metadata differs")
    write(out / "post.meta.json", new_meta)
    print(f"{channel} #{n}: props, narration, quiz answer and metadata byte-equal", flush=True)
    return new_post, old_post, out


def add_narration(channel, new_post, old_post, out, old_bundle, new_bundle, narrate):
    audio = f"audio/{channel}/{new_post.name}"
    narrate(new_post.with_suffix(".narration.json"), new_bundle / "public" / audio)
    shutil.copytree(new_bundle / "public" / audio, old_bundle / "public" / audio, dirs_exist_ok=True)
    voiced_props(old_post.with_suffix(".json"), audio, out / "legacy.props.json")
    voiced_props(new_post.with_suffix(".json"), audio, out / "new.props.json")


def compare(channel, n, out, old_bundle, new_bundle, frames):
    composition = CHANNELS[channel][0]
    old, new = out / "legacy.mp4", out / "new.mp4"
    started = time.monotonic()
    for bundle, path in ((old_bundle, old), (new_bundle, new)):
        render(bundle, composition, path.with_suffix(".props.json"), path, frames)
    a, b = probe(old), probe(new)
    mean, minimum = ssim(old, new, out / "frames.ssim", min(a["frames"], b["frames"]))
    errors = []
    for probe_result in (a, b):
        try:
            qa_video(channel, probe_result)
        except ValueError as error:
            errors.append(str(error))
    if frames and any(probe_result["frames"] != 30 for probe_result in (a, b)):
        errors.append("sample did not render exactly 30 frames")
    if a["contract"] != b["contract"]:
        errors.append("ffprobe contract differs")
    if (abs(a["frames"] - b["frames"]) > 1 or
        any(abs(a[track] - b[track]) > 1 / 30 for track in ("videoSeconds", "audioSeconds"))):
        errors.append("duration differs by more than one frame")
    if mean < 0.98 or minimum < 0.95:
        errors.append("SSIM below 0.98 mean / 0.95 min")
    report = {"channel": channel, "n": n, "meanSsim": mean, "minSsim": minimum, "legacy": a, "new": b,
              "metadata": "byte-equal", "answer": "byte-equal", "sampleFrames": frames, "errors": errors, "wallSeconds": round(time.monotonic() - started, 1)}
    write(out / "result.json", report)
    print(f"| {channel} | {n} | {mean:.6f} | {minimum:.6f} | {a['videoSeconds']:.6f} / {b['videoSeconds']:.6f} | "
          f"{a['lufs']:.2f} / {b['lufs']:.2f} | byte-equal | {'FAIL: ' + '; '.join(errors) if errors else 'PASS'} |", flush=True)
    return not errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", action="append", metavar="CHANNEL:N", help="limit the golden suite to this post")
    parser.add_argument("--full", action="store_true", help="render every frame of the requested posts")
    args = parser.parse_args()
    if (os.environ.get("PUBLISH_MODE") or "dry") != "dry":
        raise ValueError("Golden comparison supports only dry runs")
    cases = [(channel, n) for channel, numbers in SUITE.items() for n in numbers]
    if args.case:
        pieces = [case.split(":", 1) for case in args.case]
        cases = [(channel, int(n)) for channel, n in pieces]
        if any(channel not in CHANNELS or n < 1 for channel, n in cases):
            parser.error("each case must select the Kaun Hoon Main config and positive post number")
    legacy_checkout()
    prepared = [(channel, n, *prepare(channel, n)) for channel, n in cases]
    renders = [(channel, n, new_post, old_post, out, None if args.full else SAMPLES[(channel, n)])
               for channel, n, new_post, old_post, out in prepared if args.full or (channel, n) in SAMPLES]
    if not renders:
        return
    narrate = narrator(ROOT)
    old_bundle, new_bundle = bundles()
    print("| Config | Post | Mean SSIM | Minimum SSIM | Legacy/new video seconds | Legacy/new LUFS | Metadata | Result |", flush=True)
    success = True
    for channel, n, new_post, old_post, out, frames in renders:
        add_narration(channel, new_post, old_post, out, old_bundle, new_bundle, narrate)
        success = compare(channel, n, out, old_bundle, new_bundle, frames) and success
    raise SystemExit(0 if success else 1)


if __name__ == "__main__":
    main()
