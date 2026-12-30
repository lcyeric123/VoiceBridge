#!/usr/bin/env python3
"""VoiceBridge voice steps.

Step 1: check whether the music contains singing vocals.
        If yes, keep that part as-is (original singing, not translated).
        If no, ignore it.
Step 2: split speech vocals into different speakers:
        Speaker 1, Speaker 2, Speaker 3, ...
Step 3: name each speaker. Named voices go into the voice library
        and can be reused next time after previewing a clip.
"""
import json, os

LIBRARY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_library.json")

def load_library():
    if os.path.exists(LIBRARY):
        with open(LIBRARY, encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_library(lib):
    with open(LIBRARY, "w", encoding="utf-8") as f:
        json.dump(lib, f, ensure_ascii=False, indent=2)

def step1_check_singing(segments):
    """segments: [{start,end,kind}] kind in {speech, singing, background}"""
    singing = [s for s in segments if s.get("kind") == "singing"]
    if singing:
        print(f"Step 1: singing vocals found ({len(singing)} parts) — keep original, do not translate.")
    else:
        print("Step 1: no singing vocals — nothing to keep.")
    return singing

def step2_split_speakers(segments):
    speakers = {}
    for s in segments:
        if s.get("kind") == "speech":
            speakers.setdefault(s.get("speaker", "Speaker 1"), []).append(s)
    for name in sorted(speakers):
        print(f"Step 2: {name} — {len(speakers[name])} lines")
    return speakers

def step3_name_speakers(speakers, names=None):
    """names: {speaker_id: display_name}; unnamed speakers keep their number."""
    lib = load_library()
    named = {}
    for sid in sorted(speakers):
        display = (names or {}).get(sid) or lib.get(sid, {}).get("name") or sid
        named[sid] = display
        lib[sid] = {"name": display, "lines": len(speakers[sid])}
        print(f"Step 3: {sid} named as {display}")
    save_library(lib)
    return named

if __name__ == "__main__":
    demo = [
        {"start": 0, "end": 5, "kind": "singing"},
        {"start": 5, "end": 9, "kind": "speech", "speaker": "Speaker 1"},
        {"start": 9, "end": 13, "kind": "speech", "speaker": "Speaker 2"},
        {"start": 13, "end": 17, "kind": "speech", "speaker": "Speaker 1"},
        {"start": 17, "end": 20, "kind": "speech", "speaker": "Speaker 3"},
    ]
    step1_check_singing(demo)
    sp = step2_split_speakers(demo)
    step3_name_speakers(sp, {"Speaker 1": "Host"})
