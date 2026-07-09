"""
The background worker. It watches the League client and:
  - accepts the ready-check when a match is found,
  - bans the highest-priority available champion,
  - picks and locks in the highest-priority available champion.

Detection is EVENT-DRIVEN. Instead of polling endpoints on a fixed timer, it
opens the LCU's WebSocket event stream and subscribes only to the ready-check,
champ-select, and gameflow resources. The client pushes an event whenever any
of those change, so reactions are near-instant and the app sits idle (near-zero
CPU) the rest of the time. If the WebSocket library or connection isn't
available, it automatically falls back to plain polling - behaviour is
otherwise identical.

Actions still fire at a RANDOM moment inside a configurable [min, max] window
(so the timing looks human, not mechanical), always capped to fire safely
before the in-game timer runs out. A tiny scheduler wakes the loop exactly when
a pending action is due, so event-driven detection and delayed firing coexist.

Make sure pick_priority only contains champions you own, or the client will
reject the lock-in. Every step is written to worker.log and the live status.
"""

import base64
import json
import logging
import os
import random
import ssl
import threading
import time

import requests

from lcu import find_connection

try:
    import websocket  # provided by the 'websocket-client' package
    _HAVE_WS = True
except Exception:
    _HAVE_WS = False

LOG_PATH = os.path.join(os.path.expanduser("~"), ".lol-auto-lobby", "worker.log")
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

logger = logging.getLogger("lol-auto-lobby")
logger.setLevel(logging.DEBUG)
_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
_handler.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-7s %(message)s"))
if not logger.handlers:
    logger.addHandler(_handler)

_TIMER_MARGIN = 2.0            # seconds kept between our action and timer expiry
_READY_CHECK_WINDOW = 10.0
_READY_CHECK_MARGIN = 1.5
_WS_HEARTBEAT = 5.0           # idle re-check interval when events are driving
_WS_RECV_TIMEOUT = 5.0

# Only subscribe to the resources we actually use.
_WS_RESOURCES = [
    "OnJsonApiEvent_lol-matchmaking_v1_ready-check",
    "OnJsonApiEvent_lol-champ-select_v1_session",
    "OnJsonApiEvent_lol-gameflow_v1_gameflow-phase",
]


class Worker(threading.Thread):
    def __init__(self, get_config, champ_map, status_cb=None):
        super().__init__(daemon=True)
        self.get_config = get_config
        self.champ_map = champ_map
        self.status_cb = status_cb or (lambda _s: None)
        self._stop = threading.Event()
        self._wake = threading.Event()        # set by events / scheduler
        self.conn = None
        self._handled = set()                 # action ids already acted on
        self._schedule = {}                   # key -> monotonic time to fire
        self._champions_ready = False

        # WebSocket state.
        self._ws = None
        self._ws_run = False
        self._ws_connected = False

        # Live state, read by the dashboard.
        self.state = {
            "connected": False,
            "phase": None,
            "status": "Starting...",
            "mode": "starting",
            "position": "",
            "updated": time.time(),
        }

    def stop(self):
        self._stop.set()
        self._wake.set()

    def _set_state(self, **kwargs):
        self.state.update(kwargs)
        self.state["updated"] = time.time()

    def _status(self, msg, level=logging.INFO):
        logger.log(level, msg)
        self._set_state(status=msg)
        try:
            self.status_cb(msg)
        except Exception:
            pass

    @staticmethod
    def _random_delay(lo, hi, time_left=None, margin=_TIMER_MARGIN):
        """A random delay in [lo, hi], capped so we still act before the
        timer (time_left seconds) runs out."""
        try:
            lo = max(0.0, float(lo))
            hi = max(lo, float(hi))
        except (TypeError, ValueError):
            lo, hi = 1.0, 4.0
        delay = random.uniform(lo, hi)
        if time_left is not None:
            delay = min(delay, max(0.0, time_left - margin))
        return delay

    # ============================================================ main loop
    def run(self):
        logger.info("Worker started (websocket=%s)", _HAVE_WS)
        while not self._stop.is_set():
            cfg = self.get_config()
            try:
                if self.conn is None:
                    self.conn = find_connection(cfg.get("install_lockfile") or None)
                    if self.conn is None:
                        self._set_state(connected=False, phase=None, mode="offline")
                        self._status("Waiting for League client...")
                        self._stop.wait(2.0)
                        continue
                    self._set_state(connected=True)
                    self._status("Connected to client")
                    if not self._champions_ready or self.champ_map.count() == 0:
                        self._refresh_champion_data()
                        self._champions_ready = True
                self._serve_connection(cfg)
            except requests.RequestException as exc:
                self._status(f"Client connection lost ({exc.__class__.__name__})",
                              logging.WARNING)
            except Exception as exc:
                logger.exception("Unhandled error in worker")
                self._status(f"Error: {exc}", logging.ERROR)
            finally:
                self._stop_ws()

            # Connection ended; reset and reconnect after a short pause.
            self.conn = None
            self._schedule.clear()
            self._handled.clear()
            self._set_state(connected=False, phase=None, mode="offline")
            if not self._stop.is_set():
                self._stop.wait(1.0)

    def _serve_connection(self, cfg):
        """Drive one live client connection until it drops or we stop."""
        self._tick(cfg)                       # seed state (may be mid-lobby)

        ws_ok = self._start_ws()
        self._set_state(mode="events" if ws_ok else "polling")
        if ws_ok:
            logger.info("Event stream connected")

        while not self._stop.is_set():
            if ws_ok and not self._ws_connected:
                break                         # websocket dropped -> reconnect
            cfg = self.get_config()
            idle = _WS_HEARTBEAT if ws_ok else float(cfg.get("poll_interval", 0.5))
            self._wake.wait(self._next_wake_timeout(idle))
            self._wake.clear()
            if self._stop.is_set():
                break
            try:
                self._tick(cfg)
            except requests.RequestException:
                break
            if self.conn is None:
                break

    def _next_wake_timeout(self, idle):
        """Sleep until the next scheduled action is due, or the idle interval,
        whichever is sooner (events can wake us earlier)."""
        if self._schedule:
            soonest = min(self._schedule.values()) - time.monotonic()
            return max(0.0, min(soonest, idle))
        return idle

    # ------------------------------------------------------------- websocket
    def _start_ws(self):
        if not _HAVE_WS:
            return False
        try:
            auth = base64.b64encode(f"riot:{self.conn.password}".encode()).decode()
            ws = websocket.create_connection(
                f"wss://127.0.0.1:{self.conn.port}/",
                header=[f"Authorization: Basic {auth}"],
                sslopt={"cert_reqs": ssl.CERT_NONE},
                suppress_origin=True,
                timeout=5,
            )
            ws.settimeout(_WS_RECV_TIMEOUT)
            for res in _WS_RESOURCES:
                ws.send(json.dumps([5, res]))
            self._ws = ws
            self._ws_run = True
            self._ws_connected = True
            threading.Thread(target=self._ws_listen, daemon=True).start()
            return True
        except Exception:
            logger.warning("WebSocket unavailable, using polling", exc_info=True)
            self._stop_ws()
            return False

    def _ws_listen(self):
        ws = self._ws
        while self._ws_run and not self._stop.is_set():
            try:
                ws.recv()                     # payload ignored; any event = "re-evaluate"
            except websocket.WebSocketTimeoutException:
                continue
            except Exception:
                break
            self._wake.set()                  # nudge the main loop
        self._ws_connected = False
        self._wake.set()

    def _stop_ws(self):
        self._ws_run = False
        self._ws_connected = False
        if self._ws is not None:
            try:
                self._ws.close()
            except Exception:
                pass
        self._ws = None

    # --------------------------------------------------------- evaluation
    def _refresh_champion_data(self):
        try:
            summary = self.conn.get_json("/lol-game-data/assets/v1/champion-summary.json")
            if summary:
                n = self.champ_map.ingest_lcu_summary(summary)
                logger.info("Loaded %d champions from client", n)
            else:
                logger.warning("champion-summary.json request returned no data")
        except Exception:
            logger.exception("Failed to load champion-summary.json from client")

        if self.champ_map.count() == 0:
            logger.error("Champion map is EMPTY after refresh - name resolution "
                         "will fail. Check network/client access.")

    def _tick(self, cfg):
        phase = self._phase()
        if phase is None:
            self.conn = None
            self._set_state(connected=False, phase=None)
            return
        self._set_state(phase=phase)
        if cfg.get("enable_auto_accept", True):
            self._handle_ready_check(cfg)
        if phase == "ChampSelect":
            self._handle_champ_select(cfg)
        else:
            # Leaving champ select: drop per-action state, but keep the
            # ready-check "accept" schedule (it's managed by _handle_ready_check).
            self._handled.clear()
            for key in [k for k in self._schedule if k != "accept"]:
                self._schedule.pop(key, None)
            if self.state.get("position"):
                self._set_state(position="")

    def _phase(self):
        r = self.conn.request("GET", "/lol-gameflow/v1/gameflow-phase")
        return r.json() if r.status_code == 200 else None

    def _handle_ready_check(self, cfg):
        r = self.conn.request("GET", "/lol-matchmaking/v1/ready-check")
        if r.status_code != 200:
            self._schedule.pop("accept", None)
            return
        data = r.json()
        pending = (data.get("state") == "InProgress"
                   and data.get("playerResponse") == "None")
        if not pending:
            self._schedule.pop("accept", None)
            return

        now = time.monotonic()
        if "accept" not in self._schedule:
            elapsed = float(data.get("timer", 0) or 0)
            time_left = max(0.0, _READY_CHECK_WINDOW - elapsed)
            delay = self._random_delay(
                cfg.get("accept_delay_min", 1.0), cfg.get("accept_delay_max", 4.0),
                time_left=time_left, margin=_READY_CHECK_MARGIN)
            self._schedule["accept"] = now + delay
            self._status(f"Match found - accepting in {delay:.1f}s")

        if now >= self._schedule["accept"]:
            self.conn.request("POST", "/lol-matchmaking/v1/ready-check/accept")
            self._schedule.pop("accept", None)
            self._status("Match accepted")

    def _handle_champ_select(self, cfg):
        session = self.conn.get_json("/lol-champ-select/v1/session")
        if not session:
            logger.debug("champ-select session unavailable")
            return

        cell = session.get("localPlayerCellId")
        actions = session.get("actions", [])
        bans = session.get("bans", {})

        # My assigned role (top/jungle/middle/bottom/utility), or "" if none.
        position = ""
        for p in session.get("myTeam", []) or []:
            if p.get("cellId") == cell:
                position = (p.get("assignedPosition") or "").lower()
                break
        if self.state.get("position") != position:
            self._set_state(position=position)

        timer = session.get("timer") or {}
        ms_left = timer.get("adjustedTimeLeftInPhase")
        time_left = (ms_left / 1000.0) if isinstance(ms_left, (int, float)) else None

        banned = set(bans.get("myTeamBans", [])) | set(bans.get("theirTeamBans", []))
        intents, picked = set(), set()
        for phase in actions:
            for a in phase:
                cid = a.get("championId") or 0
                if not cid or a.get("type") != "pick":
                    continue
                (picked if a.get("completed") else intents).add(cid)

        pick_block = banned | intents | picked
        avoid = cfg.get("avoid_banning_teammate_intents", True)
        ban_block = banned | picked | (intents if avoid else set())

        my_actions = [
            a for phase in actions for a in phase
            if a.get("actorCellId") == cell
            and a.get("isInProgress") and not a.get("completed")
            and a.get("id") not in self._handled
        ]
        if not my_actions:
            return

        now = time.monotonic()
        for a in my_actions:
            aid = a.get("id")
            atype = a.get("type")

            if atype == "ban" and not cfg.get("enable_auto_ban", True):
                continue
            if atype == "pick" and not cfg.get("enable_auto_pick", True):
                continue
            if atype not in ("ban", "pick"):
                continue

            if aid not in self._schedule:
                if atype == "ban":
                    lo, hi = cfg.get("ban_delay_min", 2.0), cfg.get("ban_delay_max", 6.0)
                else:
                    lo, hi = cfg.get("pick_delay_min", 2.0), cfg.get("pick_delay_max", 6.0)
                delay = self._random_delay(lo, hi, time_left=time_left)
                self._schedule[aid] = now + delay
                self._status(f"{atype.capitalize()} in {delay:.1f}s")
                continue

            if now < self._schedule[aid]:
                continue

            if atype == "ban":
                cid, reason = self._choose(self._priority_for(cfg, "ban", position), ban_block)
                verb = "Banned"
            else:
                cid, reason = self._choose(self._priority_for(cfg, "pick", position), pick_block)
                verb = "Picked"

            if cid:
                self._complete(aid, cid, verb)
            else:
                self._status(f"Auto-{atype} skipped: {reason}", logging.WARNING)
                self._handled.add(aid)
                self._schedule.pop(aid, None)

    def _priority_for(self, cfg, kind, position):
        """Return the priority list for this action, honoring per-role lists.

        If position-aware lists are enabled and the assigned role has a
        non-empty list, use it; otherwise fall back to the flat default list.
        """
        if cfg.get("position_lists_enabled") and position:
            by_pos = cfg.get(f"{kind}_priority_by_position") or {}
            role_list = by_pos.get(position)
            if role_list:
                return role_list
        return cfg.get(f"{kind}_priority", [])

    def _choose(self, names, blocked):
        if not names:
            return None, "no champions configured in priority list"
        if self.champ_map.count() == 0:
            return None, "champion list not loaded yet (check log / connection)"

        tried = []
        for name in names:
            cid = self.champ_map.resolve(name)
            if cid is None:
                suggestion = self.champ_map.suggest(name)
                tried.append(f"'{name}' unrecognized"
                              + (f" (did you mean {', '.join(suggestion)}?)" if suggestion else ""))
                continue
            if cid in blocked:
                tried.append(f"{self.champ_map.display(cid)} already banned/picked")
                continue
            return cid, None

        return None, "; ".join(tried) if tried else "all champions in list unavailable"

    def _complete(self, action_id, champion_id, verb):
        r = self.conn.request(
            "PATCH",
            f"/lol-champ-select/v1/session/actions/{action_id}",
            json={"championId": champion_id, "completed": True},
        )
        if r.status_code in (200, 204):
            self._handled.add(action_id)
            self._schedule.pop(action_id, None)
            self._status(f"{verb} {self.champ_map.display(champion_id)}")
        else:
            logger.error("PATCH action %s failed: HTTP %s - %s",
                         action_id, r.status_code, r.text[:300])
            self._status(f"{verb} FAILED (HTTP {r.status_code}) - see worker.log",
                          logging.ERROR)
