#!/usr/bin/env python3
"""VoiceBridge setup: install all dependencies."""
import subprocess, sys
DEPS=["yt-dlp","demucs","faster-whisper","piper-tts[zh]","sherpa-onnx","transformers","sentencepiece","torch"]
def install():
    for d in DEPS:
        print("Installing",d)
        subprocess.check_call([sys.executable,"-m","pip","install","--no-cache-dir",d])
    print("All dependencies installed. Models in models/ folder.")
if __name__=="__main__":
    install()
