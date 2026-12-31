#!/usr/bin/env python3
"""VoiceBridge automatic mode — no AI operator needed.

Usage:
  VB run <video-url> [--out DIR] [--route en-zh]
  python voicebridge_auto.py <video-url>

Submit a link and the program does everything itself:
  download (yt-dlp) -> split vocals/background (Demucs, singing kept in
  background) -> speakers (sherpa-onnx) -> STT (faster-whisper)
  -> local translation (Opus-MT) -> clone each speaker's own voice on the
  user's Kaggle GPU (VoxCPM2, quota consent asked once) -> poll with
  heartbeat -> download cloned lines -> render dub + background + watermark.

Config (~/.voicebridge/config.json):
  {"kaggle_api_token": "KGAT_...", "kaggle_username": "you",
   "gpu_fusion": true, "watermark": true}
The token is the user's own Kaggle API token. It is never printed.
"""
import argparse, base64, json, os, pathlib, re, subprocess, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
CONFIG = pathlib.Path.home() / ".voicebridge" / "config.json"

def log(step, msg):
    print(f"[{time.strftime('%H:%M:%S')}] [{step}] {msg}", flush=True)

def run(cmd, **kw):
    log("run", " ".join(str(c)[:80] for c in cmd))
    r = subprocess.run(cmd, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"command failed ({r.returncode}): {cmd[0]}")
    return r

def load_config():
    cfg = {}
    if CONFIG.exists():
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    cfg.setdefault("kaggle_api_token", os.environ.get("KAGGLE_API_TOKEN", ""))
    cfg.setdefault("kaggle_username", os.environ.get("KAGGLE_USERNAME", ""))
    cfg.setdefault("gpu_fusion", True)
    cfg.setdefault("watermark", True)
    return cfg

# ---------- 1. download ----------
def download(url, job):
    if "music.youtube.com" in url:
        raise SystemExit("Rejected: YouTube Music links are not supported.")
    out = job / "source.%(ext)s"
    base = [sys.executable, "-m", "yt_dlp", "--no-playlist",
            "-f", "bv*[height<=1080]+ba/b[height<=1080]/b",
            "--merge-output-format", "mp4", "-o", str(out), url]
    r = subprocess.run(base)
    if r.returncode != 0:  # certificate chains on some networks
        log("download", "retrying with --no-check-certificates")
        run(base[:-1] + ["--no-check-certificates", url])
    files = [p for p in job.glob("source.*")]
    if not files:
        raise RuntimeError("download produced no file")
    log("download", f"saved {files[0].name}")
    return files[0]

# ---------- 2. split ----------
def split(video, job):
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video),
         "-vn", "-ar", "44100", "-ac", "2", str(job / "audio.wav")])
    run([sys.executable, "-m", "demucs", "--two-stems=vocals",
         "-o", str(job / "separated"), str(job / "audio.wav")])
    base = job / "separated" / "htdemucs" / "audio"
    vocals, background = base / "vocals.wav", base / "no_vocals.wav"
    assert vocals.exists() and background.exists(), "split failed"
    log("split", "vocals + background ready (singing stays in background)")
    return vocals, background


def split_on_kaggle(video, job, cfg):
    """Split vocals/background on the user's Kaggle GPU (Demucs is GPU-hungry).
    Audio goes up as compact mp3 in the notebook code; stems come back as mp3."""
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vn",
         "-ar", "44100", "-ac", "2", "-b:a", "128k", str(job / "audio.mp3")])
    b64 = base64.b64encode((job / "audio.mp3").read_bytes()).decode()
    code = (
        "import base64, pathlib, subprocess, sys\n"
        "subprocess.run([sys.executable,'-m','pip','install','-q','demucs'],check=True)\n"
        "import torch; assert torch.cuda.is_available(), 'No CUDA GPU'\n"
        "print('GPU:', torch.cuda.get_device_name(0), flush=True)\n"
        f"AUDIO_B64 = {b64!r}\n"
        "work = pathlib.Path('/kaggle/working')\n"
        "(work/'audio.mp3').write_bytes(base64.b64decode(AUDIO_B64))\n"
        "subprocess.run([sys.executable,'-m','demucs','--two-stems=vocals','-d','cuda',"
        "'-o',str(work/'separated'),str(work/'audio.mp3')],check=True)\n"
        "base = work/'separated'/'htdemucs'/'audio'\n"
        "for name in ('vocals','no_vocals'):\n"
        "    subprocess.run(['ffmpeg','-y','-v','error','-i',str(base/f'{name}.wav'),"
        "'-b:a','192k',str(work/f'{name}.mp3')],check=True)\n"
        "subprocess.run([sys.executable,'-m','pip','install','-q','faster-whisper'],check=True)\n"
        "from faster_whisper import WhisperModel\n"
        "wm = WhisperModel('small', device='cuda', compute_type='float16')\n"
        "segs, info = wm.transcribe(str(base/'vocals.wav'), vad_filter=True)\n"
        "lines = [{'start': round(x.start,2), 'end': round(x.end,2), 'text': x.text.strip()} for x in segs if x.text.strip()]\n"
        "import json as _json; (work/'lines.json').write_text(_json.dumps({'language': info.language, 'lines': lines}, ensure_ascii=False))\n"
        "print('DONE split+stt', len(lines), flush=True)\n")
    kg = Kaggle(cfg)
    slug = "voicebridge-split-" + time.strftime("%Y%m%d%H%M%S")
    res = kg.call("save_notebook", {
        "newTitle": slug, "text": code, "language": "python",
        "kernelType": "script", "isPrivate": True, "enableGpu": True,
        "enableInternet": True, "datasetDataSources": [],
        "competitionDataSources": [], "kernelDataSources": [],
        "categoryIds": [], "machineShape": "NvidiaTeslaT4"})
    log("kaggle", f"split dispatched {res.get('ref', slug)}")
    user = cfg["kaggle_username"] or res.get("ref", "/").split("/")[2]
    deadline = time.time() + 3600
    while time.time() < deadline:
        st = kg.call("get_notebook_session_status", {"userName": user, "kernelSlug": slug})
        status = st.get("status", "?")
        log("kaggle", f"split heartbeat status={status}")
        if status == "COMPLETE":
            break
        if status in ("ERROR", "CANCELLED", "CANCEL_ACKNOWLEDGED"):
            raise RuntimeError(f"Kaggle split job {status}")
        time.sleep(30)
    out = kg.call("list_notebook_session_output", {"userName": user, "kernelSlug": slug})
    got = {}
    for f in out.get("files", []):
        if f["file_name"] in ("vocals.mp3", "no_vocals.mp3", "lines.json"):
            dest = job / f["file_name"]
            urllib.request.urlretrieve(f["url"], dest)
            assert dest.stat().st_size > 1000
            got[f["file_name"]] = dest
    if len(got) != 3:
        raise RuntimeError(f"split output incomplete: {list(got)}")
    data = json.loads(got["lines.json"].read_text(encoding="utf-8"))
    log("split", f"vocals + background + {len(data['lines'])} STT lines back from Kaggle GPU")
    return got["vocals.mp3"], got["no_vocals.mp3"], data["lines"]

# ---------- 3. speakers ----------
def speakers(vocals, job):
    """Return [(start, end, speaker_id)] via sherpa-onnx; fallback one speaker."""
    seg_model = ROOT / "models/sherpa-onnx-pyannote-segmentation-3-0/model.onnx"
    emb_model = ROOT / "models/wespeaker.onnx"
    mono = job / "vocals-16k.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(vocals),
         "-ar", "16000", "-ac", "1", str(mono)])
    if not (seg_model.exists() and emb_model.exists()):
        log("speakers", "models missing, treating as one speaker")
        return [(0.0, 1e9, 0)], mono
    try:
        import sherpa_onnx, wave
        import numpy as np
        cfg = sherpa_onnx.OfflineSpeakerDiarizationConfig(
            segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
                pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                    model=str(seg_model))),
            embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(emb_model)),
            clustering=sherpa_onnx.FastClusteringConfig(num_clusters=-1, threshold=0.5),
            min_duration_on=0.3, min_duration_off=0.5)
        sd = sherpa_onnx.OfflineSpeakerDiarization(cfg)
        w = wave.open(str(mono))
        audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        result = sd.process(audio).sort_by_start_time()
        segs = [(round(s.start, 2), round(s.end, 2), int(s.speaker)) for s in result]
        # merge tiny fragments into neighbours; cap at 8 speakers
        segs = [s for s in segs if s[1] - s[0] >= 0.8] or segs
        ids = sorted({s[2] for s in segs})[:8]
        remap = {old: i for i, old in enumerate(ids)}
        segs = [(a, b, remap.get(c, 0)) for a, b, c in segs]
        log("speakers", f"{len(ids)} speaker(s), {len(segs)} segments")
        return segs, mono
    except Exception as e:
        log("speakers", f"diarization failed ({e}), one speaker")
        return [(0.0, 1e9, 0)], mono

def speaker_of(segs, start, end):
    best, best_overlap = 0, -1.0
    for a, b, spk in segs:
        overlap = min(end, b) - max(start, a)
        if overlap > best_overlap:
            best, best_overlap = spk, overlap
    return best

# ---------- 4. STT ----------
def stt(mono):
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")
    import wave
    import numpy as np
    w = wave.open(str(mono))
    audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    segs, info = model.transcribe(audio, vad_filter=True)
    lines = [{"start": round(s.start, 2), "end": round(s.end, 2),
              "text": s.text.strip()} for s in segs if s.text.strip()]
    log("stt", f"language={info.language} lines={len(lines)}")
    return lines

# ---------- 5. local translation ----------
ROUTES = {"en-zh": "Helsinki-NLP/opus-mt-en-zh"}
def translate(lines, route):
    if route not in ROUTES:
        raise SystemExit(f"route {route} not ready yet; available: {list(ROUTES)}")
    from transformers import MarianMTModel, MarianTokenizer
    name = ROUTES[route]
    tok = MarianTokenizer.from_pretrained(name)
    model = MarianMTModel.from_pretrained(name)
    for ln in lines:
        ids = tok([ln["text"]], return_tensors="pt", padding=True)
        ln["zh"] = tok.decode(model.generate(**ids, max_length=160)[0],
                              skip_special_tokens=True).strip()
        log("translate", f"{ln['start']:6.2f}s {ln['zh']}")
    return lines

# ---------- 6. reference voices ----------
def references(mono, segs, lines, job):
    """Cut up to 10s of clean speech per speaker for cloning."""
    refs = {}
    for spk in sorted({ln["speaker"] for ln in lines}):
        spans = [(a, b) for a, b, s in segs if s == spk and b - a >= 2]
        if not spans:
            spans = [(ln["start"], ln["end"]) for ln in lines if ln["speaker"] == spk]
        total = sum(b - a for a, b in spans)
        if total < 3:
            log("clone", f"speaker {spk}: only {total:.1f}s, too short to clone")
            continue
        parts, need = [], 10.0
        for i, (a, b) in enumerate(spans):
            take = min(b - a, need)
            part = job / f"ref-{spk}-{i}.wav"
            run(["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-t", str(take),
                 "-i", str(mono), "-ar", "16000", "-ac", "1", str(part)])
            parts.append(part); need -= take
            if need <= 0:
                break
        ref = job / f"speaker-{spk}-ref.wav"
        if len(parts) == 1:
            parts[0].replace(ref)
        else:
            lst = job / f"ref-{spk}.txt"
            lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
            run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                 "-i", str(lst), "-c", "copy", str(ref)])
        refs[spk] = ref
        log("clone", f"speaker {spk} reference {ref.name}")
    if not refs:
        raise RuntimeError("no speaker has enough clean speech to clone")
    return refs


# ---------- voice library (named speakers, stored locally) ----------
VOICE_LIB = pathlib.Path.home() / ".voicebridge" / "voices"
def voice_library():
    VOICE_LIB.mkdir(parents=True, exist_ok=True)
    idx = VOICE_LIB / "library.json"
    return json.loads(idx.read_text(encoding="utf-8")) if idx.exists() else {}
def save_voice(name, ref_path, sample_path=None):
    """Store a named speaker's TTS reference voice locally for reuse.
    Next run it is taken from local and sent to Kaggle (or local GPU)."""
    lib = voice_library()
    dest = VOICE_LIB / f"{name}.wav"
    dest.write_bytes(pathlib.Path(ref_path).read_bytes())
    entry = {"name": name, "ref": str(dest), "saved": time.strftime("%Y-%m-%d %H:%M:%S")}
    if sample_path:
        sample = VOICE_LIB / f"{name}-sample.wav"
        sample.write_bytes(pathlib.Path(sample_path).read_bytes())
        entry["sample"] = str(sample)
    lib[name] = entry
    (VOICE_LIB / "library.json").write_text(json.dumps(lib, ensure_ascii=False, indent=2), encoding="utf-8")
    log("voices", f"saved '{name}' to local voice library")
    return entry
def name_speakers(refs, job):
    """Add user identification: play a short sample per speaker, user
    confirms who it is and names them; the voice is stored locally."""
    for spk, ref in refs.items():
        sample = job / f"speaker-{spk}-sample.wav"
        run(["ffmpeg", "-y", "-v", "error", "-t", "5", "-i", str(ref), str(sample)])
        print(f"Speaker {spk} sample: {sample}  (listen, then name them)")
        name = input(f"Name for speaker {spk} (blank = skip): ").strip()
        if name:
            save_voice(name, ref, sample)

# ---------- 7. Kaggle clone (user's own GPU quota) ----------
def kaggle_code(lines, refs):
    payload = {"refs": {str(k): base64.b64encode(v.read_bytes()).decode()
                        for k, v in refs.items()},
               "lines": [{"index": ln.get("_idx", i), "start": ln["start"], "speaker": ln["speaker"],
                          "text": ln["zh"]} for i, ln in enumerate(lines)]}
    return (
        "import base64, json, pathlib, subprocess, sys\n"
        "subprocess.run([sys.executable,'-m','pip','install','-q','voxcpm','soundfile'],check=True)\n"
        "import soundfile as sf, torch\n"
        "assert torch.cuda.is_available(), 'No CUDA GPU - stop, do not waste quota'\n"
        "print('GPU:', torch.cuda.get_device_name(0), flush=True)\n"
        f"PAYLOAD = json.loads({json.dumps(json.dumps(payload))})\n"
        "work = pathlib.Path('/kaggle/working'); work.mkdir(parents=True, exist_ok=True)\n"
        "refs = {}\n"
        "for spk, b64 in PAYLOAD['refs'].items():\n"
        "    p = work / f'speaker-{spk}-ref.wav'; p.write_bytes(base64.b64decode(b64)); refs[spk] = str(p)\n"
        "from voxcpm import VoxCPM\n"
        "model = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False)\n"
        "manifest = []\n"
        "for ln in PAYLOAD['lines']:\n"
        "    ref = refs.get(str(ln['speaker'])) or next(iter(refs.values()))\n"
        "    print('GENERATING', ln['index'] + 1, '/', len(PAYLOAD['lines']), ln['text'], flush=True)\n"
        "    wav = model.generate(text=ln['text'], reference_wav_path=ref, cfg_value=2.0, inference_timesteps=10)\n"
        "    out = work / f\"clone-line-{ln['index']:02d}.wav\"\n"
        "    sf.write(str(out), wav, model.tts_model.sample_rate)\n"
        "    info = sf.info(str(out)); assert info.frames > 0, 'empty output'\n"
        "    manifest.append({**ln, 'file': out.name, 'bytes': out.stat().st_size,\n"
        "                     'duration_s': round(info.frames / info.samplerate, 3)})\n"
        "    print('WROTE', manifest[-1], flush=True)\n"
        "(work / 'clone-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))\n"
        "print('DONE', len(manifest), 'cloned lines', flush=True)\n")

class Kaggle:
    """Direct Kaggle API with the user's own token (no AI in between)."""
    def __init__(self, cfg):
        self.token = cfg["kaggle_api_token"]
        self.user = cfg["kaggle_username"]
        self.transport = cfg.get("kaggle_transport", "")  # optional command, for testing
        if not self.transport and not (self.token and self.user):
            raise SystemExit("Set kaggle_api_token and kaggle_username in "
                             "~/.voicebridge/config.json (your own Kaggle account).")
    def call(self, tool, args):
        if self.transport:
            f = ROOT / ".kaggle-args.json"
            f.write_text(json.dumps(args))
            out = subprocess.run(self.transport.split() +
                                 ["call-tool", "--name", tool,
                                  "--arguments-file", str(f)],
                                 capture_output=True, text=True)
            if out.returncode != 0:
                raise RuntimeError(out.stderr[-500:])
            return json.loads(json.loads(out.stdout)["content"][0]["text"])
        req = urllib.request.Request(
            "https://www.kaggle.com/api/i/kernels.KernelsService/" + tool,
            data=json.dumps(args).encode(),
            headers={"Authorization": f"Bearer {self.token}",
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())

def clone_on_kaggle(lines, refs, job, cfg, assume_yes=False):
    gpus = max(1, int(cfg.get("gpus", 1)))
    if gpus > 1 and len(lines) > gpus:
        # Multi-GPU mode: user chooses how many Kaggle GPUs to spend;
        # lines are split into chunks, one job per GPU, run in parallel.
        from concurrent.futures import ThreadPoolExecutor
        indexed = [dict(ln, _idx=i) for i, ln in enumerate(lines)]
        chunks = [indexed[i::gpus] for i in range(gpus)]
        log("kaggle", f"multi-GPU mode: {gpus} GPUs, chunks {[len(c) for c in chunks]}")
        def one(idx_chunk):
            idx, chunk = idx_chunk
            sub = job / f"gpu{idx}"; sub.mkdir(exist_ok=True)
            return _clone_one(chunk, refs, sub, cfg, assume_yes=True, suffix=f"-{idx}")
        with ThreadPoolExecutor(max_workers=gpus) as ex:
            results = list(ex.map(one, enumerate(chunks)))
        got = []
        for files in results:
            for f in files:
                dest = job / f.name; dest.write_bytes(f.read_bytes()); got.append(dest)
        return sorted(got)
    return _clone_one(lines, refs, job, cfg, assume_yes)

def _clone_one(lines, refs, job, cfg, assume_yes=False, suffix=""):
    if not cfg.get("gpu_fusion", True):
        raise SystemExit("GPU fusion is off in settings; cloning needs a GPU.")
    if not assume_yes:
        ans = input("This will use your Kaggle GPU quota. Continue? [y/N] ").strip().lower()
        if ans not in ("y", "yes"):
            raise SystemExit("Cancelled; no quota used.")
    kg = Kaggle(cfg)
    slug = "voicebridge-auto-" + time.strftime("%Y%m%d%H%M%S") + suffix
    code = kaggle_code(lines, refs)
    (job / "kaggle_clone.py").write_text(code, encoding="utf-8")
    res = kg.call("save_notebook", {
        "newTitle": slug, "text": code, "language": "python",
        "kernelType": "script", "isPrivate": True, "enableGpu": True,
        "enableInternet": True, "datasetDataSources": [],
        "competitionDataSources": [], "kernelDataSources": [],
        "categoryIds": [], "machineShape": "NvidiaTeslaT4"})
    log("kaggle", f"dispatched {res.get('ref', slug)}")
    user = cfg["kaggle_username"] or res.get("ref", "/").split("/")[2]
    deadline = time.time() + 3600
    while time.time() < deadline:
        st = kg.call("get_notebook_session_status",
                     {"userName": user, "kernelSlug": slug})
        status = st.get("status", "?")
        log("kaggle", f"heartbeat status={status}")
        if status == "COMPLETE":
            break
        if status in ("ERROR", "CANCELLED", "CANCEL_ACKNOWLEDGED"):
            raise RuntimeError(f"Kaggle job {status}")
        time.sleep(30)
    else:
        raise RuntimeError("Kaggle job timed out after 1 hour")
    out = kg.call("list_notebook_session_output",
                  {"userName": user, "kernelSlug": slug})
    got = []
    for f in out.get("files", []):
        if f["file_name"].startswith("clone-line-"):
            dest = job / f["file_name"]
            urllib.request.urlretrieve(f["url"], dest)
            assert dest.stat().st_size > 1000, f"empty {dest.name}"
            got.append(dest)
    if len(got) != len(lines):
        raise RuntimeError(f"expected {len(lines)} cloned lines, got {len(got)}")
    log("kaggle", f"downloaded {len(got)} cloned lines")
    return sorted(got)

# ---------- 8. render ----------
def render(video, background, lines, cloned, job, watermark=True):
    inputs = ["-i", str(video), "-i", str(background)]
    for c in cloned:
        inputs += ["-i", str(c)]
    fc = ["[1:a]volume=0.7[bg]"]
    labels = ["[bg]"]
    for i, ln in enumerate(lines):
        ms = int(ln["start"] * 1000)
        fc.append(f"[{i+2}:a]adelay={ms}|{ms},volume=1.2[a{i}]")
        labels.append(f"[a{i}]")
    fc.append("".join(labels) +
              f"amix=inputs={len(labels)}:duration=first:dropout_transition=0,"
              "alimiter=limit=0.95[aout]")
    out = job / "VoiceBridge-output.mp4"
    logo = ROOT / "app" / "logo-transparent.png"
    if watermark and logo.exists():
        # Opening animation in code, ~2.5s: big transparent logo + name pops
        # in with the chime, name fades, logo eases (smoothstep, not linear)
        # to the top-left watermark, then the film plays. Can be disabled.
        inputs += ["-loop", "1", "-i", str(logo)]
        li = len(cloned) + 2
        ease = "(1-pow(1-min(t/2.5,1),3))"  # ease-out cubic
        fc.append(f"[{li}:v]scale=eval=frame:w='320-(320-72)*{ease}':h=-1[wm]")
        fc.append("[0:v][wm]overlay="
                  f"x='(W-w)/2*(1-{ease})+16*{ease}':"
                  f"y='(H-h)/3*(1-{ease})+16*{ease}':shortest=1[base]")
        fc.append("[base]drawtext=text='VoiceBridge':fontsize=44:fontcolor=white:"
                  "borderw=2:bordercolor=black@0.6:x=(w-text_w)/2:y=h/3+180:"
                  "alpha='if(lt(t,0.4),t/0.4,if(lt(t,1.8),1,max(0,1-(t-1.8)/0.7)))':"
                  "enable='lt(t,2.5)'[vout]")
        vmap, vcodec = "[vout]", ["-c:v", "libx264", "-preset", "veryfast"]
    else:
        vmap, vcodec = "0:v", ["-c:v", "copy"]
    cmd = ["ffmpeg", "-y", "-v", "error"] + inputs + [
        "-filter_complex", ";".join(fc), "-map", vmap, "-map", "[aout]"] + vcodec + [
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)]
    run(cmd)
    log("render", f"done {out} ({out.stat().st_size} bytes)")
    return out

# ---------- main ----------
def main():
    ap = argparse.ArgumentParser(description="VoiceBridge automatic dubbing")
    ap.add_argument("url")
    ap.add_argument("--out", default="voicebridge-jobs")
    ap.add_argument("--route", default="en-zh")
    ap.add_argument("--yes", action="store_true", help="skip Kaggle quota prompt")
    ap.add_argument("--name-voices", action="store_true",
                    help="after splitting, listen to a short sample per speaker and name them into the local voice library")
    ap.add_argument("--gpus", type=int, default=0, help="multi-GPU mode: how many Kaggle GPUs to use in parallel (0 = config)")
    ap.add_argument("--lang", default="zh", choices=["zh", "en"], help="interface language")
    ap.add_argument("--resume", default="", help="resume an existing job folder, skipping finished steps")
    ap.add_argument("--voice", default="",
                    help="reuse a named voice from the local library instead of cutting a new reference")
    args = ap.parse_args()
    cfg = load_config()
    if args.gpus:
        cfg["gpus"] = args.gpus
    job = pathlib.Path(args.resume) if args.resume else pathlib.Path(args.out) / time.strftime("%Y%m%d-%H%M%S")
    job.mkdir(parents=True, exist_ok=True)
    log("voicebridge", f"job {job} url={args.url}")
    if cfg.get("gpu_fusion", True) and not args.yes:
        ans = input("This will use your Kaggle GPU quota (split + clone). Continue? [y/N] ").strip().lower()
        if ans not in ("y", "yes"):
            raise SystemExit("Cancelled; no quota used.")
    existing = list(job.glob("source.*"))
    video = existing[0] if existing else download(args.url, job)
    if existing: log("voicebridge", f"resume: using {video.name}")
    # GPU-heavy steps (Demucs split, Whisper STT, VoxCPM2 clone) run on the
    # user's Kaggle GPU. Local only: download, speaker check, translation,
    # reference cutting, render.
    cached_vocals = job / "separated/htdemucs/audio/vocals.wav"
    cached_bg = job / "separated/htdemucs/audio/no_vocals.wav"
    if cached_vocals.exists() and cached_bg.exists() and (job / "lines.json").exists():
        log("voicebridge", "resume: split + STT + translation already done")
        vocals, background = cached_vocals, cached_bg
        segs, mono = speakers(vocals, job)
        lines = json.loads((job / "lines.json").read_text(encoding="utf-8"))
        for ln in lines:
            ln["speaker"] = speaker_of(segs, ln["start"], ln["end"])
        refs = references(mono, segs, lines, job)
        cloned = clone_on_kaggle(lines, refs, job, cfg, assume_yes=True)
        out = render(video, background, lines, cloned, job, cfg.get("watermark", True))
        log("voicebridge", f"ALL DONE -> {out}"); print(out); return
    if cfg.get("gpu_fusion", True) and cfg.get("split_on_kaggle", True):
        vocals, background, lines = split_on_kaggle(video, job, cfg)
        segs, mono = speakers(vocals, job)
    else:
        vocals, background = split(video, job)
        segs, mono = speakers(vocals, job)
        lines = stt(mono)
    if not lines:
        raise SystemExit("No speech found.")
    for ln in lines:
        ln["speaker"] = speaker_of(segs, ln["start"], ln["end"])
    lines = translate(lines, args.route)
    (job / "lines.json").write_text(json.dumps(lines, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
    refs = references(mono, segs, lines, job)
    if args.voice:
        lib = voice_library()
        if args.voice not in lib:
            raise SystemExit(f"voice '{args.voice}' not in local library: {list(lib)}")
        refs = {spk: pathlib.Path(lib[args.voice]["ref"]) for spk in refs}
        log("voices", f"reusing local voice '{args.voice}' -> Kaggle")
    if args.name_voices:
        name_speakers(refs, job)
    cloned = clone_on_kaggle(lines, refs, job, cfg, assume_yes=args.yes)
    out = render(video, background, lines, cloned, job, cfg.get("watermark", True))
    log("voicebridge", f"ALL DONE -> {out}")
    print(out)

if __name__ == "__main__":
    main()
