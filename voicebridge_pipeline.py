#!/usr/bin/env python3
"""VoiceBridge pipeline — open-source components, wired together.

Download : yt-dlp          (already tested)
Split    : Demucs         (vocals / background; singing kept original)
STT      : Whisper        (speech to text + timestamps)
Speakers : pyannote.audio (Speaker 1 / 2 / 3 ...), then naming + library
Translate: user-supplied LLM API, with per-line time limit
Dub      : user-supplied TTS API, cloned from each speaker's own voice
Render   : ffmpeg         (dub + background + subtitles)
"""
import os, subprocess, sys

STEPS = ["download", "split", "stt", "speakers", "name", "translate", "dub", "render"]

def check_tools():
    tools = {}
    for name, cmd in [("yt-dlp", [sys.executable, "-m", "yt_dlp", "--version"]),
                      ("ffmpeg", ["ffmpeg", "-version"])]:
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
            tools[name] = (out.stdout or out.stderr).splitlines()[0]
        except Exception as e:
            tools[name] = f"missing ({e})"
    for pkg in ["demucs", "faster_whisper", "pyannote.audio"]:
        try:
            __import__(pkg.split(".")[0])
            tools[pkg] = "installed"
        except Exception:
            tools[pkg] = "not installed yet"
    return tools

if __name__ == "__main__":
    print("VoiceBridge pipeline steps:", " -> ".join(STEPS))
    for k, v in check_tools().items():
        print(f"  {k}: {v}")
