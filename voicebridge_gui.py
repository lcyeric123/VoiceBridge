#!/usr/bin/env python3
"""VoiceBridge GUI — plain native window (tkinter). No HTML.
Home: paste video link, press Download. Settings: Kaggle binding,
GPU fusion, watermark/animation, translation route, TTS platform.
開啓動畫 is code-drawn; watermark can be closed.
"""
import json, os, tkinter as tk
from tkinter import ttk

SETTINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")

def load_settings():
    if os.path.exists(SETTINGS):
        with open(SETTINGS, encoding="utf-8") as f: return json.load(f)
    return {"gpu_fusion": False, "kaggle_api": "", "show_animation": True,
            "show_watermark": True, "route": "en-zh", "tts_platform": "local-piper"}

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("VoiceBridge"); self.geometry("760x520")
        self.settings = load_settings()
        tabs = ttk.Notebook(self); tabs.pack(fill="both", expand=True)
        home = ttk.Frame(tabs); settings = ttk.Frame(tabs); voices = ttk.Frame(tabs)
        tabs.add(home, text="主頁"); tabs.add(voices, text="聲線庫"); tabs.add(settings, text="設定")
        ttk.Label(home, text="視頻鏈接：").pack(anchor="w", padx=16, pady=(16, 4))
        self.url = ttk.Entry(home, width=80); self.url.pack(padx=16)
        ttk.Button(home, text="運行", command=self.download).pack(padx=16, pady=10, anchor="w")
        self.status = ttk.Label(home, text=""); self.status.pack(padx=16, anchor="w")
        self.progress = ttk.Progressbar(home, length=680); self.progress.pack(padx=16, pady=8)
        # Voices (Windows GUI only): add user identification, listen to a
        # short sample, confirm who it is, name them, store TTS locally.
        ttk.Label(voices, text="添加用戶識別").pack(anchor="w", padx=16, pady=(16, 4))
        ttk.Label(voices, text="視頻拆分後，揀講者樣本試聽，確認後命名。").pack(anchor="w", padx=16)
        self.sample_path = ttk.Entry(voices, width=80); self.sample_path.pack(padx=16, pady=6)
        ttk.Button(voices, text="試聽樣本", command=self.listen_sample).pack(padx=16, pady=4, anchor="w")
        ttk.Label(voices, text="名稱：").pack(anchor="w", padx=16, pady=(10, 4))
        self.voice_name = ttk.Entry(voices, width=40); self.voice_name.pack(padx=16)
        ttk.Button(voices, text="確認並保存聲線", command=self.save_voice).pack(padx=16, pady=10, anchor="w")
        self.voice_status = ttk.Label(voices, text=""); self.voice_status.pack(padx=16, anchor="w")
        # Settings
        self.kaggle = ttk.Entry(settings, width=60)
        self.kaggle.insert(0, self.settings.get("kaggle_api", ""))
        ttk.Label(settings, text="Kaggle API：").grid(row=0, column=0, sticky="w", padx=16, pady=8)
        self.kaggle.grid(row=0, column=1, pady=8)
        self.gpu = tk.BooleanVar(value=self.settings.get("gpu_fusion", False))
        ttk.Checkbutton(settings, text="顯卡融合（Kaggle，用額度前先問）",
                        variable=self.gpu).grid(row=1, column=0, columnspan=2, sticky="w", padx=16)
        self.anim = tk.BooleanVar(value=self.settings.get("show_animation", True))
        ttk.Checkbutton(settings, text="開啓動畫",
                        variable=self.anim).grid(row=2, column=0, columnspan=2, sticky="w", padx=16)
        self.wm = tk.BooleanVar(value=self.settings.get("show_watermark", True))
        ttk.Checkbutton(settings, text="水印",
                        variable=self.wm).grid(row=3, column=0, columnspan=2, sticky="w", padx=16)
        ttk.Label(settings, text="翻譯路線：").grid(row=4, column=0, sticky="w", padx=16, pady=8)
        self.route = ttk.Combobox(settings, values=["en-zh", "en-yue", "zh-yue", "yue-zh"])
        self.route.set(self.settings.get("route", "en-zh")); self.route.grid(row=4, column=1, pady=8)
        ttk.Label(settings, text="多顯卡模式（Kaggle 顯卡數量）：").grid(row=5, column=0, sticky="w", padx=16, pady=8)
        self.gpus = ttk.Spinbox(settings, from_=1, to=8, width=6)
        self.gpus.set(self.settings.get("gpus", 1)); self.gpus.grid(row=5, column=1, pady=8, sticky="w")
        ttk.Button(settings, text="保存設定", command=self.save).grid(row=6, column=0, padx=16, pady=12, sticky="w")
        if self.settings.get("show_animation"): self.play_animation()
        elif self.settings.get("show_watermark"): self.show_watermark()

    def play_animation(self):
        # Code-drawn logo: full window, shrink to top-left watermark.
        # Video cover stays paused behind it; playback after animation.
        c = tk.Canvas(self, bg="#0f1420", highlightthickness=0)
        c.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._anim_canvas, self._step = c, 0
        self._animate()

    def _animate(self):
        import math
        total, t = 60, self._step / 60
        ease = 1 - (1 - t) ** 3
        w, h = self.winfo_width() or 760, self.winfo_height() or 520
        size = 380 + (52 - 380) * ease
        x, y = w/2 + (44 - w/2) * ease, h/2 + (44 - h/2) * ease
        c = self._anim_canvas; c.delete("all")
        pts = []
        for i in range(41):
            pts += [x - size/2 + size*i/40,
                    y + math.sin(i/40*math.pi*6) * size*0.22*(1-abs(i/40-.5))]
        c.create_line(*pts, fill="#ffb454", width=max(2, int(size/28)), smooth=True, capstyle="round")
        if t < 0.6:
            c.create_text(x, y + size*0.42, text="VoiceBridge", fill="#eef2f8",
                          font=("Arial", int(34-18*ease), "bold"))
        self._step += 1
        if self._step <= total: self.after(16, self._animate)
        else:
            c.destroy()
            if self.settings.get("show_watermark"): self.show_watermark()

    def show_watermark(self):
        wm = tk.Label(self, text="VoiceBridge", font=("Arial", 10, "bold"),
                      fg="#ffb454", bg="#1a2233", padx=8, pady=3)
        wm.place(x=10, y=10)
        wm.bind("<Button-1>", lambda e: wm.destroy())

    def listen_sample(self):
        path = self.sample_path.get().strip()
        if not path:
            self.voice_status.config(text="Pick a speaker sample first."); return
        os.startfile(path)  # Windows default player
    def save_voice(self):
        from voicebridge_auto import save_voice
        name, path = self.voice_name.get().strip(), self.sample_path.get().strip()
        if not name or not path:
            self.voice_status.config(text="Listen first, then enter a name."); return
        save_voice(name, path, path)
        self.voice_status.config(text=f"Saved '{name}' to local voice library.")
    def download(self):
        url = self.url.get().strip()
        if "music.youtube.com" in url:
            self.status.config(text="YouTube Music links are not supported."); return
        self.status.config(text=f"Downloading: {url}" if url else "Paste a video link first.")
        self.progress.start(12)

    def save(self):
        self.settings.update({"kaggle_api": self.kaggle.get().strip(),
            "gpu_fusion": self.gpu.get(), "show_animation": self.anim.get(),
            "show_watermark": self.wm.get(), "route": self.route.get(), "gpus": int(self.gpus.get())})
        with open(SETTINGS, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    App().mainloop()
