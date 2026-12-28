import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from voice import narrator

ROOT = Path(__file__).resolve().parents[1]
CHANNELS = {
    "kaun-hoon-main": ("EpicBharatSaga", 1080, 1920),
}
REMOTION = ROOT / "node_modules" / ".bin" / "remotion"
TARGET_LUFS = -14
FILTER = f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11"


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def write(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(args, cwd=ROOT):
    subprocess.run(args, cwd=cwd, check=True)


def capture(audio, filter_=FILTER):
    output = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", audio, "-vn", "-af",
                             f"{filter_}:print_format=json", "-f", "null", "-"], check=True,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True).stderr
    return json.loads(re.findall(r'\{\s*"input_i"[\s\S]*?\}', output)[-1])


def finalize(raw, output):
    measured = capture(raw)
    params = {name: measured[key] for name, key in (
        ("measured_I", "input_i"), ("measured_TP", "input_tp"), ("measured_LRA", "input_lra"),
        ("measured_thresh", "input_thresh"), ("offset", "target_offset"),
    )}
    second_pass = FILTER + ":linear=true:" + ":".join(f"{name}={value}" for name, value in params.items())
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
         "-af", second_pass, "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", output])


def probe(file):
    data = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", file], text=True)
    result = json.loads(data)
    video = next(s for s in result["streams"] if s["codec_type"] == "video")
    audio = next(s for s in result["streams"] if s["codec_type"] == "audio")
    video_keys = ("codec_name", "profile", "width", "height", "pix_fmt", "color_range",
                  "sample_aspect_ratio", "r_frame_rate", "avg_frame_rate")
    audio_keys = ("codec_name", "profile", "sample_rate", "channels", "channel_layout")
    return {
        "contract": { "format": result["format"]["format_name"], "video": {k: video.get(k) for k in video_keys},
                      "audio": {k: audio.get(k) for k in audio_keys} },
        "frames": int(video["nb_frames"]),
        "videoSeconds": float(video["duration"]),
        "audioSeconds": float(audio["duration"]),
        "lufs": float(capture(file)["input_i"]),
    }


def qa_video(channel, data):
    _, width, height = CHANNELS[channel]
    video, audio = data["contract"]["video"], data["contract"]["audio"]
    if (video["codec_name"], video["width"], video["height"], video["avg_frame_rate"]) != ("h264", width, height, "30/1") or (
        video["pix_fmt"] not in ("yuv420p", "yuvj420p") or audio["codec_name"] != "aac"
    ):
        raise ValueError(f"unexpected video contract: {data['contract']}")
    if not TARGET_LUFS - 1 <= data["lufs"] <= TARGET_LUFS + 1:
        raise ValueError(f"audio outside −14 ±1 LUFS: {data['lufs']}")


def voiced_props(props_file, audio_prefix, voice_props):
    props = read(props_file)
    for i, scene in enumerate(props["scenes"], 1):
        scene["audio"] = f"{audio_prefix}/scene-{i}.wav"
    write(voice_props, props)


def render(bundle, composition, props, output, frames=None):
    raw = output.with_suffix(".raw.mp4")
    args = [REMOTION, "render", bundle, composition, raw, f"--props={props}", "--image-format=jpeg",
            "--pixel-format=yuv420p", "--codec=h264", "--crf=23", "--log=error",
            f"--concurrency={os.environ.get('RENDER_CONCURRENCY', '4')}"]
    if os.environ.get("REMOTION_CHROME"):
        args.append(f"--browser-executable={os.environ['REMOTION_CHROME']}")
    if frames:
        args.append(f"--frames={frames}")
    run(args)
    finalize(raw, output)
    raw.unlink()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--channel", required=True, choices=CHANNELS)
    p.add_argument("--n", required=True, type=int)
    p.add_argument("--composition", required=True)
    args = p.parse_args()
    stem = f"post-{args.n:03d}"
    out = ROOT / "output" / args.channel / stem
    audio_prefix = f"audio/{args.channel}/{stem}"
    narrator(ROOT)(out.with_suffix(".narration.json"), ROOT / "public" / audio_prefix)
    props = out.with_suffix(".voiced.json")
    voiced_props(out.with_suffix(".json"), audio_prefix, props)
    mp4 = out.with_suffix(".mp4")
    render("src/index.tsx", args.composition, props, mp4)
    data = probe(mp4)
    qa_video(args.channel, data)
    write(out.with_suffix(".manifest.json"), data)
    print(f"[qa] {data['frames']} frames · {data['lufs']:.2f} LUFS · {mp4}", flush=True)


if __name__ == "__main__":
    main()
