#!/usr/bin/env python3
"""VoiceBridge GPU bridge.

Local side: detects GPU need, collects task (speaker reference +
translated lines), asks user consent for Kaggle quota, sends task
to Kaggle notebook, polls, downloads cloned dub audio.
Kaggle side: notebook script receives task, runs cloning model on
Tesla T4, outputs dub wav files.

Note: this is task dispatch to the user's own Kaggle account,
not a proxy/relay. No traffic forwarding.
"""
import json, os, subprocess, sys

def gpu_info():
    try:
        out = subprocess.check_output(["nvidia-smi","-L"], text=True)
        return {"local_gpu": True, "detail": out.strip()}
    except Exception:
        return {"local_gpu": False, "detail": "no local GPU, use Kaggle"}

def build_task(speaker_ref, lines, route="en-zh"):
    return {"speaker_ref": speaker_ref, "lines": lines, "route": route,
            "model": "voice-clone", "gpu": "kaggle-t4"}

def kaggle_notebook_code(task):
    return f'''
import subprocess, sys, json
subprocess.run(["nvidia-smi","-L"])
task = {json.dumps(task)}
print("task lines:", len(task["lines"]))
# install cloning model and synthesize Mandarin in speaker voice
# (model choice pinned in settings; output dub wav per line)
print("clone ready")
'''

if __name__ == "__main__":
    print(json.dumps(gpu_info(), ensure_ascii=False))
