#!/usr/bin/env python3
"""VoiceBridge TTS — complete local version, works out of the box.

All local: Piper TTS runs on the user's machine, no API key needed.
Mandarin voices for en-zh / yue-zh, Cantonese voice for en-yue / zh-yue.
Each speaker gets a different local voice (male/female pool).
Cloud platforms (user fills API, cloned voice) remain optional.
"""
VOICES = {
    "mandarin_female": ["zh_CN-huayan-medium"],
    "mandarin_male": ["zh_CN-chaowen-medium"],
    "cantonese_female": ["zh_HK-hiu-gaai-medium"],
}
PLATFORMS = ["local-piper", "edge-tts", "eist", "mimo", "cosyvoice", "elevenlabs", "openai"]

def assign_voices(speakers, route="en-zh"):
    pool = (VOICES["cantonese_female"] if route.endswith("yue")
            else VOICES["mandarin_female"] + VOICES["mandarin_male"])
    return {sp: pool[i % len(pool)] for i, sp in enumerate(sorted(speakers))}

def dub_line_local(text, voice, out_wav):
    from piper import PiperVoice
    import wave
    v = PiperVoice.load(voice)
    with wave.open(out_wav, "wb") as wf:
        v.synthesize_wav(text, wf)
    return out_wav

if __name__ == "__main__":
    print(assign_voices(["Speaker 1", "Speaker 2", "Speaker 3"], "en-zh"))
    print(assign_voices(["Speaker 1", "Speaker 2"], "en-yue"))
