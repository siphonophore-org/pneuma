# Testing

Pneuma is tested by looking at it in the dev Kodi, a Kodi in Docker with JellyCon signed in to the Test Server.

## Unit Tests

`tests/` holds tests of the helper's own logic: how it names tracks and streams, where the chapter buttons seek, which scrub thumbnail shows, what a page's rows list, and how a library's view options become its listing. `tests/kodi.py` stands in for Kodi's Python modules and reads the real strings files, so a test reads what a viewer would. They need no Kodi and no server.

```bash
python3 -m unittest discover -s tests
```

Add a test with any change to that kind of logic. What only shows on screen, such as focus and layout, is checked in the dev Kodi as below.

## Start the Dev Kodi

```bash
cd dev && docker compose up -d --build
```

* Screen: http://localhost:8080/pneuma.html. It fills the window and takes the keyboard only, like a remote: arrows move, Enter selects, Backspace goes back. Clicks never reach Kodi.
* JSON-RPC: http://localhost:8085/jsonrpc
* `skin.pneuma` and `script.pneuma.helper` are mounted from this checkout, so an edit shows after a skin reload.

On a fresh volume, sign in once through Pneuma's sign-in in the noVNC screen, with server `http://host.docker.internal:8096`. The volume keeps the sign-in. The container adds the Jellyfin Kodi repository on its first start. Install JellyCon from it once, then `kodi.py enable` switches on the two mounted add-ons. The dev Kodi has mouse input off, so the pointer in the noVNC page never steals focus from the arrow keys.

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
* With JellyCon signed out, Home shows the welcome screen, Pneuma's sign-in opens, and JellyCon's own prompts stay closed.
* A setting changed in Pneuma shows the same value in JellyCon's own settings.
* The player: the seek bar, every button, the subtitle and audio pickers, and the skip, Up next and resume dialogs.
* Home with an empty row: the next row is the top, and the hero and rows don't move between the tab bar and the first row.
* Up from every tab's titles lands on that tab, never the one beside it.
* The guide: every arrow, paging past the last row shown, and scrolling the time line both ways.
* Home with its rows in another order (**Settings → Home → Change row order**): the rows sit and scroll as they do in the first order, and Up and Down reach each one.
* A library with a filter that matches nothing: **No content** sits in the middle with **Reset** under it.
* The player's **Options**: quality, the sleep timer and playback info, on a title that plays as it is and on one the server converts.

### The Guide Without Channels

`guide.show(channels, programs)` takes a listing, so a short script can open the guide with sample channels. Each channel is `{"id", "name", "number", "logo"}`, and `programs` maps a channel id to programs with `id`, `name`, `episode`, `overview`, and `start` and `end` in epoch seconds. Run it with `RunScript(/tmp/guide_test.py)` after copying it into the container.

### The Player Without a Server Item

The dev Kodi can play a local file, which is enough to check the player's look. Make a test video with ffmpeg on the host, copy it in, and play it:

```bash
ffmpeg -f lavfi -i testsrc2=size=1920x1080:rate=24:duration=1500 -f lavfi -i sine=duration=1500 -c:v libx264 -preset ultrafast -crf 40 -c:a aac test.mp4
docker cp test.mp4 pneuma-kodi-1:/root/test.mp4
docker exec pneuma-kodi-1 kodi.py builtin "PlayMedia(/root/test.mp4)"
```

Set `Pneuma.Player.Title`, `Pneuma.Player.Subtitle` and `Pneuma.Player.Segments` on the Home window with `SetProperty` to see the title and segment marks. Quote a value with commas, such as `SetProperty(Pneuma.Player.Segments,"1,6,92,100",home)`.

## Limits

Software rendering makes motion look slower than on a real box, and 4K video won't play. Check animation and playback on a real Kodi device before a release.

## Reset

```bash
cd dev && docker compose down -v
```
