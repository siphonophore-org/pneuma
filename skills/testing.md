# Testing

Pneuma is tested by looking at it in the dev Kodi, a Kodi in Docker with JellyCon signed in to the Test Server.

## Start the Dev Kodi

```bash
cd dev && docker compose up -d --build
```

* Screen: http://localhost:8080/pneuma.html. It fills the window and takes the keyboard only, like a remote: arrows move, Enter selects, Backspace goes back. Clicks never reach Kodi.
* JSON-RPC: http://localhost:8085/jsonrpc
* `skin.pneuma` and `script.pneuma.helper` are mounted from this checkout, so an edit shows after a skin reload.

On a fresh volume, sign in to JellyCon once in the noVNC screen with server `http://host.docker.internal:8096`. The volume keeps the sign-in. The dev Kodi has mouse input off, so the pointer in the noVNC page never steals focus from the arrow keys.

## Drive It

`kodi.py` inside the container drives Kodi:

```bash
docker exec pneuma-kodi-1 kodi.py builtin 'ReloadSkin()'
```

```bash
docker exec pneuma-kodi-1 kodi.py key down down select
```

```bash
docker exec pneuma-kodi-1 kodi.py shot home
```

A shot lands in `dev/shots/`. `kodi.py log` tails `kodi.log`.

## What to Check

* Every row and grid touched fills with the Test Server's items.
* The arrow keys reach every control and leave it.
* Select on a card opens its detail page. Play starts through JellyCon.
* With JellyCon signed out, Home shows the sign-in screen and nothing errors.

## Limits

Software rendering makes motion look slower than on a real box, and 4K video won't play. Check animation and playback on a real Kodi device before a release.

## Reset

```bash
cd dev && docker compose down -v
```
