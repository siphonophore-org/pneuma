# Develop

## Run Kodi in Docker

`dev/` runs Kodi 21 in Docker with a virtual screen you open in a browser, so nothing is installed on your machine. The skin and helper folders are mounted in, so a change shows after a skin reload.

```bash
cd dev && docker compose up -d --build
```

Then open http://localhost:8080/pneuma.html. Arrows move, Enter selects, holding Enter opens the menu and Backspace goes back, like a remote.

`dev/kodi.py` drives Kodi from inside the container:

| Command | Does |
| :--- | :--- |
| `kodi.py rpc Method '{"param": 1}'` | Calls Kodi's JSON-RPC. |
| `kodi.py builtin 'ReloadSkin()'` | Runs a Kodi built-in. |
| `kodi.py key down` | Presses a key: up, down, left, right, select, back, home, info or menu. |
| `kodi.py shot name` | Saves a screenshot to `dev/shots/name.png`. |
| `kodi.py log 60` | Shows the end of `kodi.log`. |
| `kodi.py enable addon.id` | Enables an add-on Kodi found on disk. |

## Run the Tests

The helper's logic has unit tests that need no Kodi and no server:

```bash
python3 -m unittest discover -s tests
```

The **Test Skin** workflow runs them on every push, with checks of the XML, the generated row files, the strings and the versions.

## Build the Repository

```bash
python3 tools/package.py
```

It builds the Siphonophore repository into `dist/repo`: each add-on's zip, `addons.xml` with its checksum, and `repository.siphonophore.zip` for **Install from zip file**. The docs workflow publishes that folder at `pneuma.siphonophore.org/repo/`, which `kodi.siphonophore.org` forwards to, with `--keep` so a version that is already published is copied over unchanged. Building the same files twice gives the same zips.

To try it in a dev Kodi, serve `dist/` and build against that address:

```bash
python3 tools/package.py --url http://host.docker.internal:8777/repo/
```

Kodi reads zips in ranges, so serve them with a server that answers range requests. Python's `http.server` doesn't.

## Build These Docs

```bash
pip install -r .github/docs/requirements.txt
mkdocs serve
```

## Guides

The guides in `skills/` cover code, style, testing and release.
