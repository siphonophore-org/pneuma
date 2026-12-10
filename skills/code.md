# Code

How to write Pneuma's skin XML and the helper's Python.

## Layout

| Path | Holds |
| :--- | :--- |
| `skin.pneuma/xml/Home.xml` | The tab bar, hero, home rows, library grid, and search. |
| `skin.pneuma/xml/Custom_1150_Details.xml` | The detail page. The helper fills it before opening it. |
| `skin.pneuma/xml/Includes_Pneuma.xml` | Every Pneuma include, variable, and expression: backdrop, rows, cards, buttons. |
| `skin.pneuma/xml/*` (the rest) | Estuary's windows, recolored through `colors/defaults.xml`. |
| `skin.pneuma/colors/defaults.xml` | Estuary's color names with Pneuma's values, then the `pneuma_` colors. |
| `skin.pneuma/media/pneuma/` | Pneuma's own textures: card masks, the pill, shadows, gradients. |
| `script.pneuma.helper/resources/lib/source.py` | Reads JellyCon's server and saved sign-in. Builds JellyCon play paths. |
| `script.pneuma.helper/resources/lib/jellyfin.py` | Jellyfin calls with a short file cache. |
| `script.pneuma.helper/resources/lib/items.py` | Jellyfin items to Kodi list items, with art and `pneuma.*` properties. |
| `script.pneuma.helper/resources/lib/rows.py` | The `?row=` plugin paths the skin's lists read. |
| `script.pneuma.helper/resources/lib/actions.py` | `RunScript` actions: open, play, restart, played, favorite, search, refresh. |
| `script.pneuma.helper/service.py` | Publishes libraries and refreshes rows after playback. |
| `dev/` | The Docker Kodi. See [testing.md](testing.md). |

## Pneuma Owns Few Windows

Pneuma writes Home and Details itself. Every other window is Estuary's.

* Restyle an Estuary window through colors and fonts first. Rewrite it only when it is a screen people use every day, such as the video OSD.
* A rewritten window uses `Includes_Pneuma.xml` and nothing from Estuary's includes, so it can never break when an Estuary include changes.
* Never edit an Estuary include to change a Pneuma screen. Add a Pneuma include instead.

## Skin XML

* Name every Pneuma include, variable, expression, font, and color with a `Pneuma` or `pneuma_` prefix.
* Build a row with `PneumaLandscapeRow`, `PneumaPosterRow`, or `PneumaCastRow`. Never copy a list into a window.
* Every dynamic list's content ends in `$VAR[PneumaRefresh]`, so the helper can reload it after playback.
* Read item data from `ListItem.Property(pneuma.*)`, which the helper sets on every item. Never rebuild a line of facts in XML.
* Never put `$VAR[...]` inside a condition. Write an `<expression>` instead.
* Control ids: 9000s the tab bar, 2000s home rows, 3000s the library grid, 4000s search, 5000s the sign-in screen, 90 to 230 the detail page.
* Run `xmllint --noout` on every file you touch.

## Python

* Python 3 and the standard library only. No `requests`, so the helper adds no dependency beyond JellyCon.
* Use Kodi's `InfoTagVideo` setters, never `setInfo`.
* A failed Jellyfin call returns an empty row and logs at debug level. A plugin run never raises into Kodi.
* Comments say why, never what.

## Inside Kodi

Kodi runs every plugin path in a fresh Python process, and a skin can open ten of them at once.

### Plugin Runs

* A row run makes one Jellyfin call. Fetch more only for a click, never for a listing.
* Cache every listing in the helper's profile for five minutes. The cache key includes `Pneuma.Refresh`, so a refresh misses it.
* Always end a listing with `endOfDirectory`, even on failure, or Kodi waits on it.

### The Service

* The service wakes every 10 seconds and reads one file and one window property. Anything heavier waits for a change or the minute mark.
* Never block in a player callback. Set a property and return.

### JellyCon

* Read JellyCon's settings and `auth.json`. Never write them.
* Send JellyCon's device id, so the server sees one device.
* Playback is always JellyCon's `mode=PLAY` path. The helper never plays a stream itself.

### Images

* Ask Jellyfin for images at the size the card draws, through `maxWidth`. Never load an original backdrop into a card.
* Mark every remote texture `background="true"`, so Kodi loads it off the GUI thread.

## Checklist

* [ ] New names carry the `Pneuma` or `pneuma_` prefix.
* [ ] `xmllint` passes on every XML file touched.
* [ ] `python3 -m py_compile` passes on every Python file touched.
* [ ] The change was seen in the dev Kodi, per [testing.md](testing.md).
