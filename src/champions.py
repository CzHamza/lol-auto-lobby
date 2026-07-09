"""
Maps champion names (what you type) to the numeric champion IDs the LCU
API needs (e.g. Katarina -> 55).

Two sources, merged:
  1. The running League client itself
     (/lol-game-data/assets/v1/champion-summary.json) -- always current,
     needs no internet. This is the primary/most reliable source and is
     re-ingested every time the worker connects.
  2. Riot's public Data Dragon CDN, cached to disk -- used so name
     validation in the settings window works even before the client is
     running, and as a fallback if the client endpoint ever changes.

Names are normalized (lowercased, punctuation/spaces stripped) so
"Kai'Sa", "kaisa" and "KAISA" all resolve to the same champion, and
internal aliases are accepted too (e.g. "MonkeyKing" == "Wukong").
"""

import difflib
import json
import os
import re

import requests

_VERSIONS_URL = "https://ddragon.leagueoflegends.com/api/versions.json"
_CHAMPS_URL = "https://ddragon.leagueoflegends.com/cdn/{ver}/data/en_US/champion.json"


def _norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


class ChampionMap:
    def __init__(self):
        self._id_by_norm = {}   # normalized name/alias -> int champion id
        self._name_by_id = {}   # int champion id       -> display name

    def count(self):
        return len(self._name_by_id)

    def resolve(self, name):
        """Return the numeric champion id for a typed name, or None."""
        return self._id_by_norm.get(_norm(name))

    def display(self, champion_id):
        return self._name_by_id.get(champion_id, str(champion_id))

    def suggest(self, name, n=3):
        """Closest known champion names for a typo, for friendly errors."""
        matches = difflib.get_close_matches(_norm(name), self._id_by_norm, n=n)
        return [self._name_by_id[self._id_by_norm[m]] for m in matches]

    def as_list(self):
        """All champions as [{id, name, icon}], sorted by name, for the UI.

        Icons come from CommunityDragon's 'latest' CDN keyed by numeric id,
        so no game-version string is needed and it stays current on its own.
        """
        base = ("https://raw.communitydragon.org/latest/plugins/"
                "rcp-be-lol-game-data/global/default/v1/champion-icons")
        return [
            {"id": cid, "name": name, "icon": f"{base}/{cid}.png"}
            for cid, name in sorted(self._name_by_id.items(),
                                    key=lambda kv: kv[1].lower())
        ]

    # --- ingest sources -------------------------------------------------
    def ingest_ddragon(self, data):
        for champ in data["data"].values():
            cid = int(champ["key"])
            self._name_by_id.setdefault(cid, champ["name"])
            self._id_by_norm[_norm(champ["name"])] = cid
            self._id_by_norm[_norm(champ["id"])] = cid

    def ingest_lcu_summary(self, data):
        """Ingest /lol-game-data/assets/v1/champion-summary.json (a list)."""
        added = 0
        for champ in data:
            cid = champ.get("id")
            if not cid or cid < 0:      # id -1 is the "None" placeholder
                continue
            name = champ.get("name") or champ.get("alias") or str(cid)
            self._name_by_id[cid] = name
            if champ.get("name"):
                self._id_by_norm[_norm(champ["name"])] = cid
            if champ.get("alias"):
                self._id_by_norm[_norm(champ["alias"])] = cid
            added += 1
        return added


def load_champion_map(cache_path):
    """Build the initial map from Data Dragon (or its on-disk cache)."""
    cmap = ChampionMap()
    data = None
    try:
        version = requests.get(_VERSIONS_URL, timeout=10).json()[0]
        data = requests.get(_CHAMPS_URL.format(ver=version), timeout=10).json()
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
    if data:
        cmap.ingest_ddragon(data)
    return cmap
