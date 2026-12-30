#!/usr/bin/env python3
"""VoiceBridge translation — colloquial spoken style, line by line.

Rules:
- Spoken, natural Chinese, like a real person talking. Not written/formal.
- Each line must fit its original duration: short line, short translation.
- Singing lines are never translated; original singing is kept.
- Uses the user's own LLM API (OpenAI-compatible). No built-in key.
"""
import json, os, urllib.request

ROUTES = {
    "en-zh":  "English to spoken colloquial Mandarin Chinese",          # 1. develop first
    "en-yue": "English to spoken colloquial Cantonese",                  # 2. later
    "zh-yue": "Mandarin Chinese to spoken colloquial Cantonese",         # 3. later
    "yue-zh": "Cantonese to spoken colloquial Mandarin Chinese",         # 4. later
}
DEFAULT_ROUTE = "en-zh"  # English -> Mandarin first
PROMPT = """Translate each line ({route}), like a real person talking in a video.
Keep each translation short enough to speak within its duration in seconds.
Do not add explanations. Return JSON only: [{"start":..,"end":..,"text":"..."}]
Lines: {lines}"""

def translate(lines, api_key, route="en-zh", base_url="https://api.openai.com/v1", model="gpt-4o-mini"):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": PROMPT.format(route=ROUTES[route], lines=json.dumps(lines, ensure_ascii=False))}],
        "temperature": 0.3,
    }).encode()
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.load(r)
    return json.loads(data["choices"][0]["message"]["content"])

if __name__ == "__main__":
    print("Colloquial translation layer ready.")
    print("Example: 'And that is pretty much all it is to say.' (3s)")
    print("Written style : '而這基本上就是全部要說的內容了。'")
    print("Spoken style  : '好啦，基本上就係咁多啦。'")
