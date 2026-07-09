"""
Local web server for the dashboard.

Serves a single-page dashboard at /  and a small JSON API the page uses to
read live status, read/update settings, and list champions. Everything is
bound to 127.0.0.1 (localhost only) - it is never exposed to the network.
"""

import os

from flask import Flask, jsonify, request, send_from_directory


def create_app(*, get_config, set_config, get_champ_map, worker, web_dir,
               on_quit, on_reload):
    app = Flask(__name__, static_folder=None)

    @app.route("/")
    def index():
        return send_from_directory(web_dir, "index.html")

    @app.route("/api/champions")
    def champions():
        return jsonify(get_champ_map().as_list())

    @app.route("/api/status")
    def status():
        st = dict(worker.state)
        st["worker_alive"] = worker.is_alive()
        st["champion_count"] = get_champ_map().count()
        return jsonify(st)

    @app.route("/api/config", methods=["GET"])
    def read_config():
        return jsonify(get_config())

    @app.route("/api/config", methods=["POST"])
    def write_config():
        set_config(request.get_json(force=True) or {})
        return jsonify({"ok": True, "config": get_config()})

    @app.route("/api/reload", methods=["POST"])
    def reload_champions():
        count = on_reload()
        return jsonify({"ok": True, "champion_count": count})

    @app.route("/api/quit", methods=["POST"])
    def quit_app():
        on_quit()
        return jsonify({"ok": True})

    return app
