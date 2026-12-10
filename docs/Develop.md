# Develop

## Run Kodi in Docker

`dev/` runs Kodi 21 in Docker with a virtual screen you open in a browser, so nothing is installed on your machine. The skin and helper folders are mounted in, so a change shows after a skin reload.

```bash
cd dev && docker compose up -d --build
```

Then open http://localhost:8080/pneuma.html. Arrows move, Enter selects and Backspace goes back, like a remote.

`dev/kodi.py` drives Kodi from inside the container:

| Command | Does |
| :--- | :--- |
| `kodi.py rpc Method '{"param": 1}'` | Calls Kodi's JSON-RPC. |
| `kodi.py builtin 'ReloadSkin()'` | Runs a Kodi built-in. |
| `kodi.py key down` | Presses a key: up, down, left, right, select, back, home, info or menu. |
| `kodi.py shot name` | Saves a screenshot to `dev/shots/name.png`. |
| `kodi.py log 60` | Shows the end of `kodi.log`. |

## Build the Zips

```bash
tools/package.sh
```

The zips for `skin.pneuma` and `script.pneuma.helper` land in `dist/`.

## Build These Docs

```bash
pip install -r .github/docs/requirements.txt
mkdocs serve
```

## Guides

The guides in `skills/` cover code, style, testing and release.
