#!/usr/bin/env python3
"""VoiceBridge GUI — double-click window version (tkinter, no HTML, no video).

Opening animation is pure code: big logo fills the window, then shrinks
to the top-left corner as a watermark. The video cover stays paused
behind it; playback only starts after the animation finishes.
User can disable the watermark or the whole animation in settings.
"""
import os, subprocess, tkinter as tk
from tkinter import ttk

BG, CARD, TEXT, MUTED, ACCENT = "#0f1420", "#1a2233", "#eef2f8", "#9fb0c7", "#ffb454"

class VoiceBridgeApp(tk.Tk):
    def __init__(self, show_animation=True, show_watermark=True):
        super().__init__()
        self.title("VoiceBridge")
        self.geometry("900x600")
        self.configure(bg=BG)
        self.show_watermark = show_watermark
        self._build_main()
        if show_animation:
            self._play_logo_sound()
            self._play_opening_animation()
        elif show_watermark:
            self._show_watermark()

    def _play_logo_sound(self):
        # Keep the logo sound effect from the generated animation video.
        snd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app", "logo-sound.mp3")
        if os.path.exists(snd):
            try:
                subprocess.Popen(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", snd])
            except Exception:
                pass

    def _build_main(self):
        # Video cover area: paused until opening animation finishes
        self.cover = tk.Canvas(self, bg=CARD, highlightthickness=0)
        self.cover.pack(fill="both", expand=True, padx=20, pady=20)
        self.cover.create_text(450, 240, text="▶  Video cover (paused)", fill=MUTED, font=("Arial", 20))
        bar = tk.Frame(self, bg=BG); bar.pack(fill="x", padx=20, pady=10)
        tk.Label(bar, text="VoiceBridge", font=("Arial", 18, "bold"), fg=ACCENT, bg=BG).pack(side="left")
        self.url = ttk.Entry(bar, width=55); self.url.pack(side="left", padx=12)
        ttk.Button(bar, text="Start processing", command=self._start).pack(side="left")
        self.status = tk.Label(self, text="", fg=MUTED, bg=BG); self.status.pack(pady=6)

    def _play_opening_animation(self):
        # Code-drawn logo: full-window, then shrink to top-left watermark
        self.anim = tk.Canvas(self, bg=BG, highlightthickness=0)
        self.anim.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._step = 0
        self._animate()

    def _animate(self):
        total = 60  # frames
        t = self._step / total
        ease = 1 - (1 - t) ** 3
        w, h = self.winfo_width() or 900, self.winfo_height() or 600
        size = 420 + (56 - 420) * ease          # logo size shrinks
        x = w / 2 + (48 - w / 2) * ease         # move to top-left
        y = h / 2 + (48 - h / 2) * ease
        self.anim.delete("all")
        # sound-wave logo drawn with code
        import math
        pts = []
        for i in range(41):
            px = x - size / 2 + size * i / 40
            py = y + math.sin(i / 40 * math.pi * 6) * size * 0.22 * (1 - abs(i / 40 - .5))
            pts += [px, py]
        self.anim.create_line(*pts, fill=ACCENT, width=max(2, int(size / 28)), smooth=True, capstyle="round")
        if t < 0.6:
            self.anim.create_text(x, y + size * 0.42, text="VoiceBridge",
                                  fill=TEXT, font=("Arial", int(36 - 20 * ease), "bold"))
        self._step += 1
        if self._step <= total:
            self.after(16, self._animate)
        else:
            self.anim.destroy()
            if self.show_watermark:
                self._show_watermark()
            self.status.config(text="Ready. Video can start playing now.")

    def _show_watermark(self):
        wm = tk.Label(self, text="VoiceBridge", font=("Arial", 11, "bold"),
                      fg=ACCENT, bg=CARD, padx=10, pady=4)
        wm.place(x=12, y=12)
        wm.bind("<Button-1>", lambda e: wm.destroy())  # click to close watermark

    def _start(self):
        u = self.url.get().strip()
        self.status.config(text=("Queued: " + u) if u else "Please paste a video URL first.")

if __name__ == "__main__":
    VoiceBridgeApp(show_animation=True, show_watermark=True).mainloop()
