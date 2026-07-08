"""
The background worker. It polls the League client and:
  - accepts the ready-check when a match is found,
  - bans the highest-priority available champion the instant your ban
    action opens,
  - picks and locks in the highest-priority available champion when your
    pick action opens.

Every champion in your priority lists is treated as available to pick,
regardless of ownership (the client's ownership endpoint proved unreliable
in testing) - so make sure pick_priority only contains champions you
actually own, or the client itself will reject the lock-in.

All three behaviours are individually toggleable via the config.

Every meaningful step is written to a log file
(%USERPROFILE%\\.lol-auto-lobby\\worker.log) as well as pushed to the tray
status callback, so if a pick/ban ever silently fails to happen, the log
will say exactly why (unresolved name, blocked, PATCH rejected, etc).
"""

import logging
import os
import threading

import requests

from lcu import find_connection

LOG_PATH = os.path.join(os.path.expanduser("~"), ".lol-auto-lobby", "worker.log")
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

logger = logging.getLogger("lol-auto-lobby")
logger.setLevel(logging.DEBUG)
_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
_handler.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-7s %(message)s"))
if not logger.handlers:
    logger.addHandler(_handler)


class Worker(threading.Thread):
    def __init__(self, get_config, champ_map, status_cb=None):
        super().__init__(daemon=True)
        self.get_config = get_config          # callable -> current config dict
        self.champ_map = champ_map
        self.status_cb = status_cb or (lambda _s: None)
        self._stop = threading.Event()
        self.conn = None
        self._handled = set()                 # action ids already acted on

    def stop(self):
        self._stop.set()

    def _status(self, msg, level=logging.INFO):
        logger.log(level, msg)
        try:
            self.status_cb(msg)
        except Exception:
            pass

    # ------------------------------------------------------------------ loop
    def run(self):
        logger.info("Worker started")
        while not self._stop.is_set():
            cfg = self.get_config()
            interval = float(cfg.get("poll_interval", 0.5))
            try:
                if self.conn is None:
                    self.conn = find_connection(cfg.get("install_lockfile") or None)
                    if self.conn is None:
                        self._status("Waiting for League client...")
                        self._stop.wait(2.0)
                        continue
                    self._status("Connected to client")
                    self._refresh_champion_data()
                self._tick(cfg)
            except requests.RequestException as exc:
                self.conn = None
                self._status(f"Client connection lost ({exc.__class__.__name__})",
                              logging.WARNING)
            except Exception as exc:  # keep the loop alive on any hiccup
                logger.exception("Unhandled error in worker tick")
                self._status(f"Error: {exc}", logging.ERROR)
            self._stop.wait(interval)

    def _refresh_champion_data(self):
        """Pull the champion list straight from the client (no internet
        required). Ownership is intentionally NOT checked or filtered on -
        every champion in your pick_priority list is treated as available,
        since the ownership endpoint proved unreliable in testing."""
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
                         "will fail for everything. Check network/client access.")

    def _tick(self, cfg):
        phase = self._phase()
        if phase is None:
            self.conn = None
            return
        if cfg.get("enable_auto_accept", True):
            self._handle_ready_check()
        if phase == "ChampSelect":
            self._handle_champ_select(cfg)
        else:
            if self._handled:
                self._handled.clear()

    # --------------------------------------------------------------- helpers
    def _phase(self):
        r = self.conn.request("GET", "/lol-gameflow/v1/gameflow-phase")
        return r.json() if r.status_code == 200 else None

    def _handle_ready_check(self):
        r = self.conn.request("GET", "/lol-matchmaking/v1/ready-check")
        if r.status_code != 200:
            return
        data = r.json()
        if data.get("state") == "InProgress" and data.get("playerResponse") == "None":
            self.conn.request("POST", "/lol-matchmaking/v1/ready-check/accept")
            self._status("Match accepted")

    def _handle_champ_select(self, cfg):
        session = self.conn.get_json("/lol-champ-select/v1/session")
        if not session:
            logger.debug("champ-select session unavailable")
            return

        cell = session.get("localPlayerCellId")
        actions = session.get("actions", [])
        bans = session.get("bans", {})

        # Work out which champions are unavailable.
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

        # Any in-progress action belonging to us that we haven't handled yet.
        my_actions = [
            a for phase in actions for a in phase
            if a.get("actorCellId") == cell
            and a.get("isInProgress") and not a.get("completed")
            and a.get("id") not in self._handled
        ]
        if not my_actions:
            return

        for a in my_actions:
            aid = a.get("id")
            atype = a.get("type")
            if atype == "ban":
                if not cfg.get("enable_auto_ban", True):
                    continue
                cid, reason = self._choose(cfg.get("ban_priority", []), ban_block, None)
                if cid:
                    self._complete(aid, cid, "Banned")
                else:
                    self._status(f"Auto-ban skipped: {reason}", logging.WARNING)
                    self._handled.add(aid)  # don't spam the log every poll
            elif atype == "pick":
                if not cfg.get("enable_auto_pick", True):
                    continue
                cid, reason = self._choose(cfg.get("pick_priority", []), pick_block, None)
                if cid:
                    self._complete(aid, cid, "Picked")
                else:
                    self._status(f"Auto-pick skipped: {reason}", logging.WARNING)
                    self._handled.add(aid)

    def _choose(self, names, blocked, ownership_filter):
        """Return (champion_id, reason_if_none)."""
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
            if ownership_filter is not None and cid not in ownership_filter:
                tried.append(f"{self.champ_map.display(cid)} not owned on this account")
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
            self._status(f"{verb} {self.champ_map.display(champion_id)}")
        else:
            logger.error("PATCH action %s failed: HTTP %s - %s",
                         action_id, r.status_code, r.text[:300])
            self._status(f"{verb} FAILED (HTTP {r.status_code}) - see worker.log",
                          logging.ERROR)
            # Don't mark as handled - allow a retry on the next poll in case
            # it was a transient error (e.g. hover not yet registered).