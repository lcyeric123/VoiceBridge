# VoiceBridge

Open-source automatic video dubbing. Paste a link, walk away: the program
downloads the video, splits vocals from background (singing stays original),
detects speakers, transcribes, translates locally, clones each speaker's own
voice on your own Kaggle GPU, and renders the dubbed film. No AI operator
needed — it runs on your computer.

Routes: English → Mandarin (ready); English → Cantonese,
Mandarin → Cantonese, Cantonese → Mandarin (planned).
YouTube Music links are rejected.

## Install

### Windows
Download `VoiceBridge-Setup.exe` from Releases and run the graphical
installer. Choose components (GUI, CLI, local models, GPU fusion).
Then install dependencies from **Settings → Install dependencies**,
or run `VB setup` in a terminal.

### Linux
```bash
bash install.sh
VB setup
```

### From source
```bash
git clone https://github.com/lcyeric123/VoiceBridge
cd VoiceBridge
python3 VB.py setup
```

## Configure your Kaggle GPU (voice cloning)

Cloning needs a GPU. VoiceBridge uses **your own** Kaggle account and quota —
it asks for consent before every run and never uses anyone else's.

1. Create a Kaggle account and an API token (Kaggle → Settings → API).
2. Create `~/.voicebridge/config.json`:
   ```json
   {
     "kaggle_api_token": "KGAT_your_token_here",
     "kaggle_username": "your_kaggle_username",
     "gpu_fusion": true,
     "watermark": true
   }
   ```
3. Keep the token private. Never commit it to Git.

## Use

### Automatic mode (recommended)
```bash
VB run https://youtu.be/VIDEO_ID
```
The program does everything itself and prints progress with timestamps:
download → split → speakers → speech-to-text → local translation →
clone each speaker on Kaggle (heartbeat while waiting) → render.
Output lands in `voicebridge-jobs/<timestamp>/VoiceBridge-output.mp4`.

### GUI
```bash
python3 voicebridge_gui.py
```
Paste a link, press download. Settings hold Kaggle binding, GPU fusion,
opening animation / watermark switches, and translation route.
The opening animation is code-drawn (transparent background, logo + name
only, ~2.5s with chime): the name pops and fades, the logo eases to a
top-left watermark, then the video plays.
Click the watermark to hide it, or disable the whole animation in settings.

### CLI / TUI
```bash
python3 voicebridge_cli.py <url>   # command version
python3 voicebridge_tui.py         # terminal UI, mouse clickable
```

## How it works

| Step | Component |
|---|---|
| Download | yt-dlp (YouTube / Bilibili / other supported sites) |
| Split vocals / background | Demucs on your Kaggle GPU |
| Speaker detection | sherpa-onnx |
| Speech to text | faster-whisper on your Kaggle GPU |
| Translation | Opus-MT, local, line by line with timestamps |
| Voice cloning | VoxCPM2 on your Kaggle GPU, from each speaker's own voice |
| Render | ffmpeg (dub + background + watermark animation) |

Each speaker gets their own cloned voice — never a preset voice.
Singing in the background music is kept original, not translated.

## Editing / developing

- `voicebridge_auto.py` — the automatic pipeline (`VB run`)
- `voicebridge_gui.py` / `voicebridge_cli.py` / `voicebridge_tui.py` — interfaces
- `voicebridge_download.py`, `voicebridge_stt.py`, `voicebridge_translate.py`,
  `voicebridge_voices.py`, `voicebridge_tts.py`, `voicebridge_render.py` — modules
- `setup.py` / `install.sh` / `voicebridge.nsi` — installers
- `PLAN.md` — design decisions

Edit any module, then re-run `VB run <url>` to test end to end.
Build the Windows installer with NSIS: `makensis voicebridge.nsi`.

## License

Apache License 2.0 — see [LICENSE](LICENSE).
Third-party components keep their own licenses (yt-dlp, Demucs,
faster-whisper, sherpa-onnx, Opus-MT, VoxCPM2).
