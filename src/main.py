"""
System-tray entry point.

Runs a small tray icon whose menu lets you toggle auto-accept / ban / pick
and edit your prioritized champion lists. The actual work happens on a
background Worker thread; the Tk root runs on the main thread purely to host
the settings window (created on demand).
"""

import os
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox

import pystray
from PIL import Image, ImageDraw

from appconfig import load_config, save_config
from automation import Worker, LOG_PATH
from champions import load_champion_map

APP_DIR = os.path.join(os.path.expanduser("~"), ".lol-auto-lobby")
os.makedirs(APP_DIR, exist_ok=True)
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
CACHE_PATH = os.path.join(APP_DIR, "champions_cache.json")


class App:
    def __init__(self):
        self.config = load_config(CONFIG_PATH)
        self.champ_map = load_champion_map(CACHE_PATH)
        self.status_text = "Starting..."

        # Hidden Tk root; only used to spawn the settings window.
        self.root = tk.Tk()
        self.root.withdraw()

        self.worker = Worker(lambda: self.config, self.champ_map, self.set_status)
        self.icon = pystray.Icon(
            "lol-auto-lobby", self._make_image(),
            "LoL Auto Lobby", menu=self._build_menu(),
        )

    # ------------------------------------------------------------- tray glue
    def set_status(self, text):
        self.status_text = text
        try:
            self.icon.update_menu()
        except Exception:
            pass

    def _make_image(self):
        img = Image.new("RGBA", (64, 64), (24, 26, 33, 255))
        d = ImageDraw.Draw(img)
        d.ellipse((8, 8, 56, 56), fill=(46, 178, 132, 255))
        d.ellipse((22, 22, 42, 42), fill=(24, 26, 33, 255))
        return img

    def _toggle(self, key):
        def handler(icon, item):
            self.config[key] = not self.config.get(key, True)
            save_config(CONFIG_PATH, self.config)
            self.icon.update_menu()
        return handler

    def _checked(self, key):
        return lambda item: self.config.get(key, True)

    def _build_menu(self):
        return pystray.Menu(
            pystray.MenuItem(lambda item: f"Status: {self.status_text}",
                             lambda icon, item: None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Auto Accept", self._toggle("enable_auto_accept"),
                             checked=self._checked("enable_auto_accept")),
            pystray.MenuItem("Auto Ban", self._toggle("enable_auto_ban"),
                             checked=self._checked("enable_auto_ban")),
            pystray.MenuItem("Auto Pick", self._toggle("enable_auto_pick"),
                             checked=self._checked("enable_auto_pick")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Edit champions...", self._open_settings),
            pystray.MenuItem("Reload champion list", self._reload_champs),
            pystray.MenuItem("Open log file", self._open_log),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", self._quit),
        )

    # --------------------------------------------------------------- actions
    def _open_settings(self, icon, item):
        self.root.after(0, self._show_settings_window)

    def _reload_champs(self, icon, item):
        def do():
            self.champ_map = load_champion_map(CACHE_PATH)
            self.worker.champ_map = self.champ_map
            self.worker._owned_ids = None
            if self.worker.conn is not None:
                self.worker._refresh_champion_data()
            self.set_status(f"Champion list reloaded ({self.champ_map.count()} champions)")
        threading.Thread(target=do, daemon=True).start()

    def _open_log(self, icon, item):
        try:
            os.startfile(os.path.dirname(LOG_PATH))
        except Exception:
            subprocess.Popen(["explorer", os.path.dirname(LOG_PATH)])

    def _show_settings_window(self):
        win = tk.Toplevel(self.root)
        win.title("LoL Auto Lobby - Champions")
        win.geometry("460x500")
        win.attributes("-topmost", True)

        tk.Label(win, text="Ban priority  (one per line, top = highest)",
                 anchor="w").pack(fill="x", padx=10, pady=(10, 0))
        ban_txt = tk.Text(win, height=9)
        ban_txt.pack(fill="both", expand=True, padx=10)
        ban_txt.insert("1.0", "\n".join(self.config.get("ban_priority", [])))

        tk.Label(win, text="Pick priority  (one per line, top = highest)",
                 anchor="w").pack(fill="x", padx=10, pady=(10, 0))
        pick_txt = tk.Text(win, height=9)
        pick_txt.pack(fill="both", expand=True, padx=10)
        pick_txt.insert("1.0", "\n".join(self.config.get("pick_priority", [])))

        def save():
            ban_list = [ln.strip() for ln in ban_txt.get("1.0", "end").splitlines() if ln.strip()]
            pick_list = [ln.strip() for ln in pick_txt.get("1.0", "end").splitlines() if ln.strip()]

            unknown = []
            for name in ban_list + pick_list:
                if self.champ_map.resolve(name) is None:
                    hint = ", ".join(self.champ_map.suggest(name)) or "no close match"
                    unknown.append(f"  {name}  ->  {hint}")
            if unknown and not messagebox.askyesno(
                "Unknown champions",
                "These names weren't recognized and will be ignored:\n\n"
                + "\n".join(unknown) + "\n\nSave anyway?",
                parent=win,
            ):
                return

            self.config["ban_priority"] = ban_list
            self.config["pick_priority"] = pick_list
            save_config(CONFIG_PATH, self.config)
            self.icon.update_menu()
            win.destroy()

        tk.Button(win, text="Save", width=14, command=save).pack(pady=10)

    def _quit(self, icon, item):
        self.worker.stop()
        self.icon.stop()
        self.root.after(0, self.root.destroy)

    # ------------------------------------------------------------------- run
    def run(self):
        self.worker.start()
        self.icon.run_detached()   # tray on its own thread
        self.root.mainloop()       # Tk owns the main thread


if __name__ == "__main__":
    App().run()