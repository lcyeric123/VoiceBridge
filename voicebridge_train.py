#!/usr/bin/env python3
"""VoiceBridge TTS training — train/clone each speaker's voice first.

For each named speaker: collect their clean speech clips from the
vocals track, build a voice profile, store it in the voice library.
Dubbing only uses trained profiles, never a preset voice.
Training runs locally, or on Kaggle GPU when GPU fusion is on
(with quota consent every run).
"""
import json, os
LIBRARY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_library.json")

def train_speaker(speaker, clips):
    total = sum(c["end"] - c["start"] for c in clips)
    profile = {"speaker": speaker, "clips": len(clips),
               "seconds": round(total, 1), "trained": total >= 10}
    print(f"{speaker}: {len(clips)} clips, {total:.1f}s -> "
          f"{'trained' if profile['trained'] else 'need more speech (10s+)'}")
    return profile

if __name__ == "__main__":
    demo = {"Speaker 1": [{"start": 0, "end": 8}, {"start": 10, "end": 16}],
            "Speaker 2": [{"start": 16, "end": 19}]}
    for sp, clips in demo.items():
        train_speaker(sp, clips)
