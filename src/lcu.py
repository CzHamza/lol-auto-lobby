"""
Handles finding and talking to the League Client (LCU) local API.

The League client runs a local HTTPS server. To talk to it we need:
  - the port it is listening on
  - a per-session password (auth token)

We discover those two things in one of two ways:
  1. Reading the command line of the running LeagueClientUx.exe process
     (most reliable, works regardless of where the game is installed).
  2. Falling back to the client's `lockfile` on disk.

All requests use HTTP Basic auth (username is always "riot") and the
client's self-signed certificate, so TLS verification is disabled.
"""

import re
import subprocess

import requests
import urllib3

# The client uses a self-signed cert; silence the resulting warning.
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Common install locations for the lockfile fallback.
LOCKFILE_PATHS = [
    r"C:\Riot Games\League of Legends\lockfile",
    r"C:\Program Files\Riot Games\League of Legends\lockfile",
    r"C:\Program Files (x86)\Riot Games\League of Legends\lockfile",
]

# Flag so the PowerShell helper never flashes a console window.
_CREATE_NO_WINDOW = 0x08000000


class LCUConnection:
    """A live connection to the League client's local API."""

    def __init__(self, port, password, protocol="https"):
        self.port = int(port)
        self.password = password
        self.protocol = protocol
        self.base_url = f"{protocol}://127.0.0.1:{self.port}"
        self.session = requests.Session()
        self.session.verify = False
        self.session.auth = ("riot", password)

    def request(self, method, endpoint, **kwargs):
        kwargs.setdefault("timeout", 5)
        return self.session.request(method, self.base_url + endpoint, **kwargs)

    def get_json(self, endpoint):
        r = self.request("GET", endpoint)
        if r.status_code == 200:
            return r.json()
        return None


def _from_process():
    """Read port + token from the running LeagueClientUx.exe command line."""
    cmd = [
        "powershell", "-NoProfile", "-Command",
        "Get-CimInstance Win32_Process -Filter \"Name = 'LeagueClientUx.exe'\" "
        "| Select-Object -ExpandProperty CommandLine",
    ]
    try:
        out = subprocess.check_output(
            cmd, stderr=subprocess.DEVNULL, creationflags=_CREATE_NO_WINDOW
        )
        text = out.decode(errors="ignore")
    except Exception:
        return None

    port = re.search(r"--app-port=(\d+)", text)
    token = re.search(r"--remoting-auth-token=([\w-]+)", text)
    if port and token:
        return LCUConnection(port.group(1), token.group(1))
    return None


def _from_lockfile(path):
    """Parse a lockfile of the form  name:pid:port:password:protocol."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            parts = f.read().strip().split(":")
    except OSError:
        return None
    if len(parts) < 5:
        return None
    return LCUConnection(parts[2], parts[3], parts[4])


def _verify(conn):
    """Return True if the connection actually reaches a working client."""
    try:
        r = conn.request("GET", "/lol-gameflow/v1/gameflow-phase")
        return r.status_code == 200
    except requests.RequestException:
        return False


def find_connection(extra_lockfile=None):
    """
    Try every discovery method and return the first working connection,
    or None if the client can't be reached.
    """
    conn = _from_process()
    if conn and _verify(conn):
        return conn

    paths = list(LOCKFILE_PATHS)
    if extra_lockfile:
        paths.insert(0, extra_lockfile)
    for path in paths:
        conn = _from_lockfile(path)
        if conn and _verify(conn):
            return conn
    return None
