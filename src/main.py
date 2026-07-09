"""
Entry point.

Starts three things:
  1. the background Worker (accept / ban / pick),
  2. a local Flask server hosting the browser dashboard,
  3. a minimal system-tray icon (Open Dashboard / Quit).

The dashboard is the main UI; the tray icon just keeps the app alive in the
background and gives a quick way to reopen the dashboard or quit. If pystray
isn't available for any reason, the app still runs headless and you use the
browser dashboard (with its Quit button) instead.
"""

import os
import threading
import time
import webbrowser

from appconfig import load_config, save_config
from automation import Worker
from champions import load_champion_map
from server import create_app

try:
    import pystray
    from PIL import Image, ImageDraw
    HAVE_TRAY = True
except Exception:
    HAVE_TRAY = False

APP_DIR = os.path.join(os.path.expanduser("~"), ".lol-auto-lobby")
os.makedirs(APP_DIR, exist_ok=True)
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
CACHE_PATH = os.path.join(APP_DIR, "champions_cache.json")
WEB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "web"))

HOST = "127.0.0.1"
PORT = 7331

# Config keys the dashboard is allowed to set, with a coercion function each.
_BOOL_KEYS = ("enable_auto_accept", "enable_auto_ban", "enable_auto_pick",
              "avoid_banning_teammate_intents", "position_lists_enabled")
_LIST_KEYS = ("ban_priority", "pick_priority")
_DICTLIST_KEYS = ("ban_priority_by_position", "pick_priority_by_position")
_POSITIONS = ("top", "jungle", "middle", "bottom", "utility")
_FLOAT_KEYS = ("poll_interval", "accept_delay_min", "accept_delay_max",
               "ban_delay_min", "ban_delay_max", "pick_delay_min", "pick_delay_max")


class App:
    def __init__(self):
        self.config = load_config(CONFIG_PATH)
        self.champ_map = load_champion_map(CACHE_PATH)
        self._cfg_lock = threading.Lock()
        self._quit = threading.Event()
        self.url = f"http://{HOST}:{PORT}/"

        self.worker = Worker(self.get_config, self.champ_map, status_cb=None)
        self.flask_app = create_app(
            get_config=self.get_config,
            set_config=self.set_config,
            get_champ_map=lambda: self.champ_map,
            worker=self.worker,
            web_dir=WEB_DIR,
            on_quit=self.request_quit,
            on_reload=self.reload_champions,
        )
        self.icon = self._make_icon() if HAVE_TRAY else None

    # ------------------------------------------------------------ config API
    def get_config(self):
        return self.config

    def set_config(self, data):
        with self._cfg_lock:
            for key in _BOOL_KEYS:
                if key in data:
                    self.config[key] = bool(data[key])
            for key in _LIST_KEYS:
                if key in data and isinstance(data[key], list):
                    self.config[key] = [str(x).strip() for x in data[key] if str(x).strip()]
            for key in _DICTLIST_KEYS:
                if key in data and isinstance(data[key], dict):
                    clean = {}
                    for pos, lst in data[key].items():
                        if pos in _POSITIONS and isinstance(lst, list):
                            names = [str(x).strip() for x in lst if str(x).strip()]
                            if names:
                                clean[pos] = names
                    self.config[key] = clean
            for key in _FLOAT_KEYS:
                if key in data:
                    try:
                        self.config[key] = max(0.0, float(data[key]))
                    except (TypeError, ValueError):
                        pass
            # Keep each delay max >= its min so windows stay valid.
            for lo, hi in (("accept_delay_min", "accept_delay_max"),
                           ("ban_delay_min", "ban_delay_max"),
                           ("pick_delay_min", "pick_delay_max")):
                if self.config.get(hi, 0) < self.config.get(lo, 0):
                    self.config[hi] = self.config[lo]
            save_config(CONFIG_PATH, self.config)

    def reload_champions(self):
        self.champ_map = load_champion_map(CACHE_PATH)
        self.worker.champ_map = self.champ_map
        if self.worker.conn is not None:
            try:
                self.worker._refresh_champion_data()
            except Exception:
                pass
        return self.champ_map.count()

    # --------------------------------------------------------------- tray UI
    def _make_icon(self):
        img = Image.new("RGBA", (64, 64), (1, 10, 19, 255))
        d = ImageDraw.Draw(img)
        d.polygon([(32, 6), (56, 20), (56, 44), (32, 58), (8, 44), (8, 20)],
                  outline=(200, 170, 110, 255), fill=(10, 30, 45, 255))
        d.polygon([(32, 18), (44, 25), (44, 39), (32, 46), (20, 39), (20, 25)],
                  fill=(10, 200, 185, 255))
        return pystray.Icon(
            "lol-auto-lobby", img, "LoL Auto Lobby",
            menu=pystray.Menu(
                pystray.MenuItem("Open dashboard", lambda i, it: webbrowser.open(self.url),
                                 default=True),
                pystray.MenuItem(lambda it: f"Status: {self.worker.state.get('status', '')}",
                                 lambda i, it: None, enabled=False),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Quit", lambda i, it: self.request_quit()),
            ),
        )

    # -------------------------------------------------------------- lifecycle
    def request_quit(self):
        # Delay slightly so an HTTP /api/quit response can flush first.
        threading.Timer(0.3, self._do_quit).start()

    def _do_quit(self):
        self.worker.stop()
        self._quit.set()
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass

    def _run_flask(self):
        self.flask_app.run(host=HOST, port=PORT, threaded=True, use_reloader=False)

    def run(self):
        self.worker.start()
        threading.Thread(target=self._run_flask, daemon=True).start()
        time.sleep(0.6)
        webbrowser.open(self.url)

        if self.icon is not None:
            self.icon.run()            # blocks the main thread until quit
        else:
            print(f"Dashboard running at {self.url}  (Ctrl+C to quit)")
            try:
                while not self._quit.wait(1):
                    pass
            except KeyboardInterrupt:
                pass
        self.worker.stop()


if __name__ == "__main__":
    App().run()
