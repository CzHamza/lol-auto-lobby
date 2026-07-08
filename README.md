# LoL Auto Lobby

A small Windows **system-tray app** that talks to the League client's local
API (the LCU) to:

- **Auto-accept** every ready-check the moment a match is found,
- **Auto-ban** the highest-priority available champion the instant your ban
  turn opens,
- **Auto-pick and lock in** the highest-priority available champion when your
  pick turn opens.

Each behaviour is toggleable from the tray menu, and the pick/ban lists are
fully configurable — put any champions you like, in priority order. If your
first choice is already banned or taken, it automatically falls back to the
next one on your list.

It uses the official local client API (no screen-watching, no mouse clicking),
so it's resolution-independent and doesn't need the window focused.

---

## Requirements

- Windows
- Python 3.9+ (during install, tick **"Add Python to PATH"**). `tkinter` ships
  with the standard Windows Python installer.

## Install

```bat
cd lol-auto-lobby
pip install -r requirements.txt
```

## Run

Double-click **`run.bat`**, or from a terminal:

```bat
pythonw src\main.py
```

A small icon appears in your system tray. Right-click it for the menu.

## Configure your champions

Tray menu -> **Edit champions...**

- One champion per line.
- Top line = highest priority; the app uses the first one that's still
  available.
- Names are forgiving: `Kai'Sa`, `kaisa`, and `KAISA` all work.
- Unknown names are flagged (with suggestions) before saving.

Example ban list:

```
Katarina
Yasuo
Zed
```

Settings are saved to `%USERPROFILE%\.lol-auto-lobby\config.json`, so you can
also edit that file directly if you prefer.

## Tray menu

| Item | What it does |
|------|--------------|
| Status | Live status (waiting / connected / accepted / banned / picked) |
| Auto Accept / Auto Ban / Auto Pick | Toggle each behaviour on/off |
| Edit champions... | Open the pick/ban list editor |
| Reload champion list | Re-download the champion list from Riot's CDN |
| Quit | Stop and exit |

---

## How it works

1. Finds the client's port + auth token by reading the running
   `LeagueClientUx.exe` command line (falling back to the `lockfile`).
2. Polls `gameflow-phase` and `ready-check`; accepts when a match is found.
3. In champ select, reads the session's `actions`, `bans`, and hovers to see
   what's still available, then `PATCH`es your ban/pick action to complete it.
4. Champion **names -> IDs** come from Riot's Data Dragon CDN and are cached
   locally so it keeps working offline after the first run.

## Notes & caveats

- **Terms of Service:** any automation of the League client is technically
  against Riot's ToS, so there is some theoretical account risk. You decided
  you're OK with that — just going on record here.
- If auto-detect ever fails, set `install_lockfile` in `config.json` to the
  full path of your client `lockfile`.
- Auto-pick only fires in modes that have a per-player pick action (e.g. draft
  queues). Modes without one (like ARAM's bench) will still auto-accept.
- The app never double-acts on the same turn, so it won't fight you if you
  toggle things mid-lobby.

## Project layout

```
lol-auto-lobby/
  run.bat                 Windows launcher (no console window)
  requirements.txt
  README.md
  src/
    main.py               Tray app + settings window (entry point)
    automation.py         Accept / ban / pick loop
    lcu.py                Finds + talks to the League client API
    champions.py          Champion name <-> ID map (Data Dragon + cache)
    appconfig.py          Load/save settings
```
