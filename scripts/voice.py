import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlretrieve

FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
NORMALIZE = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
             "silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-16:TP=-1.5:LRA=11")


def kokoro():
    import onnxruntime as ort
    from kokoro_onnx import Kokoro

    home = Path(os.environ.get("KOKORO_HOME", Path.home() / ".kokoro"))
    home.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        file = home / name
        if not file.exists():
            with tempfile.NamedTemporaryFile(dir=home) as part:
                urlretrieve(BASE + name, part.name)
                os.link(part.name, file)
    options = ort.SessionOptions()
    options.intra_op_num_threads = int(os.environ.get("VOICE_THREADS", "2"))
    session = ort.InferenceSession(str(home / FILES[0]), sess_options=options, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(home / FILES[1]))


def narrator(root):
    engine = os.environ.get("VOICE_ENGINE", "kokoro")
    if engine not in ("kokoro", "edge"):
        raise ValueError("VOICE_ENGINE must be kokoro or edge")
    voice = ("hm_omega", "0.92") if engine == "kokoro" else ("hi-IN-MadhurNeural", "+5%")
    cache = root / ".private" / "narration"
    cache.mkdir(parents=True, exist_ok=True)
    model = None

    def narrate(spec, dest):
        nonlocal model
        dest.mkdir(parents=True, exist_ok=True)
        lines = json.loads(spec.read_text(encoding="utf-8"))
        for i, line in enumerate(lines, 1):
            name, text = line["file"], line["text"]
            if name != f"scene-{i}.wav" or not text.strip():
                raise ValueError(f"{spec}: invalid narration scene {i}")
            key = hashlib.sha256(json.dumps([engine, voice, text], ensure_ascii=False).encode()).hexdigest()
            cached = cache / (key + ".wav")
            if not cached.exists():
                with tempfile.TemporaryDirectory(dir=cache) as tmp:
                    raw = Path(tmp) / ("raw.wav" if engine == "kokoro" else "raw.mp3")
                    if engine == "kokoro":
                        import soundfile as sf

                        model = model or kokoro()
                        audio, rate = model.create(text, voice=voice[0], speed=float(voice[1]), lang="hi")
                        sf.write(raw, audio, rate)
                    else:
                        subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice[0], f"--rate={voice[1]}",
                                        "--text", text, "--write-media", raw], check=True, timeout=90)
                    finished = Path(tmp) / "finished.wav"
                    subprocess.run(["ffmpeg", "-v", "error", "-i", raw, "-af", NORMALIZE, "-ar", "48000", "-ac", "1", finished],
                                   check=True)
                    finished.replace(cached)
            target = dest / name
            target.unlink(missing_ok=True)
            os.link(cached, target)
        print(f"[voice] {engine}: {len(lines)} scenes for {spec.stem}", flush=True)

    return narrate
