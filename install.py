#!/usr/bin/env python3
"""VoiceBridge installer — one click: download components from GitHub, unzip, ready.
Models and tools are fetched from the VoiceBridge GitHub repository releases,
so the main program stays small and updates in one place.
"""
import os, subprocess, sys, urllib.request, zipfile

REPO = "voicebridge/voicebridge"  # set after Lau binds GitHub
COMPONENTS = ["models.zip", "tools.zip"]

def install():
    for name in COMPONENTS:
        url = f"https://github.com/{REPO}/releases/latest/download/{name}"
        print(f"Downloading {name} from GitHub...")
        urllib.request.urlretrieve(url, name)
        with zipfile.ZipFile(name) as z:
            z.extractall(".")
        os.remove(name)
        print(f"{name} installed.")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
    print("VoiceBridge ready. Run: python3 voicebridge_gui.py")

if __name__ == "__main__":
    install()
