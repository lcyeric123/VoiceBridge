#!/usr/bin/env python3
"""VoiceBridge Linux TUI — runs in terminal, mouse clickable (curses)."""
import curses
ITEMS = ["Download video", "Split vocals", "Transcribe (STT)",
         "Split speakers", "Translate (English -> Mandarin)",
         "Dub voice", "Render output", "Install packages", "Quit"]
def main(stdscr):
    curses.curs_set(0); curses.mousemask(curses.ALL_MOUSE_EVENTS)
    sel = 0
    while True:
        stdscr.clear(); stdscr.addstr(1, 2, "VoiceBridge", curses.A_BOLD)
        for i, item in enumerate(ITEMS):
            stdscr.addstr(3 + i, 4, item, curses.A_REVERSE if i == sel else 0)
        stdscr.addstr(3 + len(ITEMS) + 1, 2, "Mouse click or arrow keys + Enter")
        stdscr.refresh()
        key = stdscr.getch()
        if key == curses.KEY_MOUSE:
            _, mx, my, _, _ = curses.getmouse()
            if 3 <= my < 3 + len(ITEMS):
                sel = my - 3
                if ITEMS[sel] == "Quit": return
        elif key == curses.KEY_UP: sel = (sel - 1) % len(ITEMS)
        elif key == curses.KEY_DOWN: sel = (sel + 1) % len(ITEMS)
        elif key in (10, 13):
            if ITEMS[sel] == "Quit": return
            stdscr.addstr(3 + len(ITEMS) + 3, 2, f"Running: {ITEMS[sel]} ...")
            stdscr.refresh(); stdscr.getch()
if __name__ == "__main__":
    curses.wrapper(main)
