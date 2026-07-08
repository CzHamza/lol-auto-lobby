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
    # How often to poll the client, in seconds. Lower = snappier bans.
    "poll_interval": 0.5,
    # Don't ban a champion an ally is hovering to play.
    "avoid_banning_teammate_intents": True,
    # Optional full path to the client lockfile, if auto-detect ever fails.
    "install_lockfile": "",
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
