#!/usr/bin/env python3
"""VoiceBridge downloader — YouTube / Bilibili / other platforms via yt-dlp."""
import os, subprocess, sys

SUPPORTED = ("youtube.com", "youtu.be", "bilibili.com", "b23.tv")

def download(url, out_dir="downloads"):
    if "music.youtube.com" in url:
        print("Rejected: YouTube Music links are not supported. Please use a regular YouTube or Bilibili video link.")
        return None
    os.makedirs(out_dir, exist_ok=True)
    host = url.split("/")[2] if "://" in url else ""
    platform = next((p for p in SUPPORTED if p in host), "other")
    print(f"Platform: {platform}")
    print(f"Downloading: {url}")
    cmd = [sys.executable, "-m", "yt_dlp", "--no-playlist",
           "-f", "bv*[height<=1080]+ba/b[height<=1080]/b",
           "--merge-output-format", "mp4",
           "-o", os.path.join(out_dir, "%(id)s.%(ext)s"), url]
    r = subprocess.run(cmd)
    if r.returncode != 0:
        print("Download failed. Check the link, or update yt-dlp.")
        return None
    files = sorted((os.path.join(out_dir, f) for f in os.listdir(out_dir)),
                   key=os.path.getmtime, reverse=True)
    print("Saved:", files[0] if files else "(none)")
    return files[0] if files else None

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: voicebridge_download.py <video-url> [out-dir]"); sys.exit(0)
    download(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "downloads")
