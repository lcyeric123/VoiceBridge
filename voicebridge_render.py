#!/usr/bin/env python3
"""VoiceBridge render — ffmpeg: dubbed voice + background + subtitles."""
import subprocess
def render(video, dub_audio, background_audio, out="output.mp4"):
    cmd = ["ffmpeg", "-y", "-i", video, "-i", dub_audio, "-i", background_audio,
           "-filter_complex", "[1:a][2:a]amix=inputs=2:duration=first[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-shortest", out]
    subprocess.run(cmd, check=True)
    return out
