#!/usr/bin/env python3
"""VoiceBridge GPU fusion — connect to the user's GPU program (e.g. Kaggle).

1. GPU fusion switch: when ON and a step needs a GPU, the program
   connects to Kaggle's GPU and runs there.
2. Quota prompt: every run must tell the user it will use their
   Kaggle GPU quota and ask for consent. Only run after consent.
"""
import json, os

SETTINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")

def load_settings():
    if os.path.exists(SETTINGS):
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    return {"gpu_fusion": False, "gpu_provider": "kaggle"}

def save_settings(s):
    with open(SETTINGS, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)

def ask_consent(provider="Kaggle", step="GPU step"):
    print(f"This {step} will use your {provider} GPU quota.")
    ans = input("Agree to use your GPU quota? [y/N] ").strip().lower()
    return ans in ("y", "yes")

def run_on_gpu(step, fn, consent_fn=ask_consent):
    s = load_settings()
    if not s.get("gpu_fusion"):
        print(f"GPU fusion is OFF — {step} runs locally (slower).")
        return fn(local=True)
    provider = s.get("gpu_provider", "kaggle").capitalize()
    if not consent_fn(provider, step):
        print("User did not agree — GPU step cancelled, quota untouched.")
        return None
    print(f"GPU fusion ON — connecting to {provider} GPU for {step}...")
    return fn(local=False)

if __name__ == "__main__":
    print("Settings:", load_settings())
    print("Turn GPU fusion on in settings.json, then every GPU run asks first.")
