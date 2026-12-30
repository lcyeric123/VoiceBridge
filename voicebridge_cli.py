#!/usr/bin/env python3
"""VoiceBridge CLI — command prompt version."""
import argparse, sys
def main():
    p = argparse.ArgumentParser(prog="voicebridge", description="VoiceBridge AI video dubbing")
    p.add_argument("url", nargs="?", help="YouTube / Bilibili video URL")
    p.add_argument("--lang", default="zh", help="target language (default zh)")
    a = p.parse_args()
    print("VoiceBridge")
    if not a.url:
        print("Usage: voicebridge <video-url> [--lang zh]"); return 0
    from voicebridge_download import download
    f = download(a.url)
    print(f"Downloaded: {f} -> {a.lang}")
    print("Pipeline: download -> split audio -> speakers -> translate -> clone dub -> render")
    return 0
if __name__ == "__main__":
    sys.exit(main())

# VB setup command
def vb_setup():
    from setup import install
    install()
