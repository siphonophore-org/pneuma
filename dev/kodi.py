#!/usr/bin/env python3
"""Drives the dev Kodi from inside the container.

    kodi.py rpc Method '{"param": 1}'   call JSON-RPC
    kodi.py enable addon.id             enable an add-on
    kodi.py builtin 'ReloadSkin()'      run a Kodi built-in
    kodi.py key up|down|left|right|select|back|home|info|menu
    kodi.py shot name                   save /shots/name.png
    kodi.py log [lines]                 tail kodi.log
"""
import json
import subprocess
import sys
import urllib.request

RPC = "http://127.0.0.1:8085/jsonrpc"


def rpc(method, params=None):
    body = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        body["params"] = params
    req = urllib.request.Request(
        RPC, json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.load(resp)


def main(args):
    cmd = args[0] if args else "help"
    if cmd == "rpc":
        params = json.loads(args[2]) if len(args) > 2 else None
        print(json.dumps(rpc(args[1], params), indent=1))
    elif cmd == "enable":
        for addon in args[1:]:
            print(addon, rpc("Addons.SetAddonEnabled", {"addonid": addon, "enabled": True}))
    elif cmd == "builtin":
        subprocess.run(["kodi-send", "--action=" + args[1]], check=True, stdout=subprocess.DEVNULL)
    elif cmd == "key":
        names = {
            "up": "Up", "down": "Down", "left": "Left", "right": "Right",
            "select": "Select", "back": "Back", "home": "Home",
            "info": "Info", "menu": "ContextMenu",
        }
        for key in args[1:]:
            print(rpc("Input." + names[key]).get("result"))
    elif cmd == "shot":
        name = args[1] if len(args) > 1 else "shot"
        subprocess.run(
            ["import", "-display", ":0", "-window", "root", "/shots/%s.png" % name],
            check=True,
        )
        print("/shots/%s.png" % name)
    elif cmd == "log":
        lines = args[1] if len(args) > 1 else "60"
        subprocess.run(["tail", "-n", lines, "/root/.kodi/temp/kodi.log"])
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
