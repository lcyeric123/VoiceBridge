#!/usr/bin/env python3
"""VoiceBridge STT — run before translation.

Input : vocals track from the split step (speech only, singing kept aside)
Output: lines with start/end time, speaker, original text.
Translation then works line by line with a time limit per line.
"""
import json, os, wave
import numpy as np

def transcribe(wav_path, model_size="small"):
    from faster_whisper import WhisperModel
    import subprocess, tempfile
    tmp = tempfile.mktemp(suffix=".wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav_path,
                    "-ar", "16000", "-ac", "1", tmp], check=True)
    wav_path = tmp
    w = wave.open(wav_path)
    audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if w.getnchannels() == 2:
        audio = audio[::2]
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segs, info = model.transcribe(audio, vad_filter=True)
    lines = [{"start": round(s.start, 2), "end": round(s.end, 2),
              "duration": round(s.end - s.start, 2), "text": s.text.strip()}
             for s in segs]
    return {"language": info.language, "lines": lines}

if __name__ == "__main__":
    import sys
    src = sys.argv[1] if len(sys.argv) > 1 else "test.wav"
    result = transcribe(src, "tiny")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    with open("stt-result.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
