"""Load and save the user's settings as a small JSON file."""

import json
import os

DEFAULT_CONFIG = {
    "enable_auto_accept": True,
    "enable_auto_ban": True,
    "enable_auto_pick": True,
    # First available champion in each list wins; the rest are fallbacks.
    "ban_priority": ["Katarina"],
    "pick_priority": ["Katarina"],

    # Position-aware lists. When enabled, the list for your assigned role is
    # used; if that role's list is empty (or you have no assigned position),
    # it falls back to the flat ban_priority/pick_priority above.
    # Positions use the client's names: top, jungle, middle, bottom, utility.
    "position_lists_enabled": False,
    "ban_priority_by_position": {},
    "pick_priority_by_position": {},
    # How often to poll the client, in seconds. Lower = snappier bans.
    "poll_interval": 0.5,
    # Don't ban a champion an ally is hovering to play.
    "avoid_banning_teammate_intents": True,
    # Optional full path to the client lockfile, if auto-detect ever fails.
    "install_lockfile": "",

    # Randomized human-like delays (seconds). Each action fires at a random
    # point in its [min, max] window instead of instantly, so the timing
    # doesn't look mechanical. Delays are always capped to fire safely before
    # the in-game timer runs out.
    "accept_delay_min": 1.0,
    "accept_delay_max": 4.0,
    "ban_delay_min": 2.0,
    "ban_delay_max": 6.0,
    "pick_delay_min": 2.0,
    "pick_delay_max": 6.0,
}


def load_config(path):
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                cfg.update(json.load(f))
        except Exception:
            pass
    return cfg


def save_config(path, cfg):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
