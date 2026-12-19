# Code

How to write Pneuma's skin XML and the helper's Python.

## Layout

| Path | Holds |
| :--- | :--- |
| `skin.pneuma/xml/Home.xml` | The tab bar, hero, home rows, library grids, Libraries, search, settings, and the signed-out welcome. |
| `skin.pneuma/xml/Custom_1151_Loading.xml` | The black loading screen from pressing Play to the first frame. It shows while `Pneuma.Player.Loading` is set, which `source.start` sets and the service clears. |
| `skin.pneuma/xml/Custom_1150_Details.xml` | The detail page, for a movie, show, season or episode. The helper fills it before opening it. A page opened from another page reuses the window, and `Pneuma.Details.Stack` holds the ids Back walks through. |
| `skin.pneuma/xml/Includes_Pneuma.xml` | Every Pneuma include, variable, and expression: backdrop, rows, cards, buttons, the seek bar, the choice list. |
| `skin.pneuma/xml/DialogSeekBar.xml`, `VideoOSD.xml` | The player: title, seek bar and times in the seek bar dialog, buttons in the OSD. |
| `skin.pneuma/xml/SkipDialog.xml`, `PlayNextDialog.xml`, `ResumeDialog.xml` | JellyCon's dialogs in Pneuma's look. Kodi picks the skin's copy over JellyCon's. |
| `skin.pneuma/xml/DialogSelect.xml`, `DialogNotification.xml` | Kodi's choice list and toasts in Pneuma's look. |
| `skin.pneuma/xml/*` (the rest) | Estuary's windows, recolored through `colors/defaults.xml`. |
| `skin.pneuma/colors/defaults.xml` | Estuary's color names with Pneuma's values, then the `pneuma_` colors. |
| `PneumaAccent` variables | The accent, read live from `Skin.String(pneuma.accent)` and `pneuma.accent.light` (RRGGBB) in `Includes_Pneuma.xml`, purple when unset. Settings writes both, so nothing reloads. `ACCENTS` in the helper's `settings.py` and its `media/accent` circles list the choices. |
| `skin.pneuma/media/pneuma/` | Pneuma's own textures: card masks, the pill, gradients. |
| `script.pneuma.helper/resources/lib/source.py` | Reads JellyCon's server and saved sign-in. Builds JellyCon play paths. |
| `script.pneuma.helper/resources/lib/signin.py` | The sign-in window: server, who's watching, password, Quick Connect. Saves into JellyCon. |
| `script.pneuma.helper/resources/lib/settings.py` | The rows of each Settings section, and what changing one does. |
| `script.pneuma.helper/resources/lib/guide.py` | The Live TV guide. Draws its own cells, as Kodi's lists can't size an item by its length. The service draws it on Home under the Live tab, and Down opens the same grid as a dialog that moves focus. |
| `script.pneuma.helper/resources/lib/tabs.py` | Which tabs fill the six slots 9011 to 9016, and in what order. Movie and show libraries are on unless switched off, others and Live off unless switched on. A slot of type `livetv` is the Live tab. |
| `script.pneuma.helper/resources/lib/home_rows.py` | Home's rows: key, list id, card shape, label and item types. `dev/gen_home_rows.py` writes `Includes_HomeRows.xml` from it, so run it after any change here. |
| `script.pneuma.helper/resources/skins/default/1080i/PneumaGuide.xml` | The guide dialog's focused program. It has no background, so Home's tab bar shows above it. |
| `script.pneuma.helper/resources/lib/player.py` | What's playing: logo, segments, the skip label, Up next, scrub thumbnails. Subtitle and audio pickers. |
| `dev/gen_details_rows.py` | Writes `Includes_DetailsRows.xml` and `Includes_SearchRows.xml`: the rows under a page's buttons and the Search tab's rows of results, with the variables that move focus between whichever of them list something. Run it after changing its `ROWS`. A row is built on the shared `PneumaCardRow`, and a row with nothing to list stays hidden. |
| `script.pneuma.helper/resources/skins/default/1080i/PneumaSignIn.xml` | The sign-in window's layout. |
| `script.pneuma.helper/resources/lib/jellyfin.py` | Jellyfin calls with a short file cache. |
| `script.pneuma.helper/resources/lib/items.py` | Jellyfin items to Kodi list items, with art and `pneuma.*` properties. |
| `script.pneuma.helper/resources/lib/rows.py` | The `?row=` plugin paths the skin's lists read. |
| `script.pneuma.helper/resources/lib/actions.py` | `RunScript` actions, listed at the top of the file: open, play, restart, shuffle, trailer, played, favorite, menu, library, libback, letter, guide, subtitles, audio, setting, signin, expired, refresh, playermenu, playerskip, chapter, version, picktrack, view, viewreset. |
| `script.pneuma.helper/resources/lib/reorder.py` | The reorder menu (`PneumaReorder.xml`), which arranges the tabs and Home's rows. |
| `script.pneuma.helper/resources/lib/view.py` | A library's view options (`PneumaView.xml`): the options on the left, the choices of the one in focus on the right. |
| `script.pneuma.helper/service.py` | Publishes library tabs and Home row counts, fills Home's hero once focus rests and holds the backdrop the same way, draws the Live tab's guide, fills the player's properties, and opens sign-in when signed out. |
| `dev/` | The Docker Kodi. See [testing.md](testing.md). |

## Pneuma Owns Few Windows

Pneuma writes Home, Details, the player, the choice list, toasts and JellyCon's dialogs itself. Every other window is Estuary's, in Pneuma's colors, with the shared dialog frame and buttons restyled.

* A title's buttons are one include, `PneumaTitleButtons`, on the detail page and Home's hero. It reads the title's state from window properties named by `props`, and its buttons keep ids 100 to 105 in both places.
* Never write an accent value into a window, and never use a color file for it. Use `$VAR[PneumaAccent]` or one of its shades in `Includes_Pneuma.xml`, so the accent setting reaches it live. Inside an `$INFO[...]` prefix a `$VAR` isn't read, so text there takes a named color such as `pneuma_dim`.
* Restyle an Estuary window through colors and fonts first. Rewrite it only when it is a screen people use every day, such as the video OSD.
* A rewritten window uses `Includes_Pneuma.xml` and nothing from Estuary's includes, so it can never break when an Estuary include changes.
* Never edit an Estuary include to change a Pneuma screen. Add a Pneuma include instead.

## Skin XML

* Name every Pneuma include, variable, expression, font, and color with a `Pneuma` or `pneuma_` prefix.
* Build a row with `PneumaLandscapeRow`, `PneumaPosterRow`, `PneumaSquareRow` (all three wrap `PneumaCardRow`), or `PneumaCastRow`. Never copy a list into a window.
* Cards are `PneumaLandscapeCard` and `PneumaPosterCard` (`PneumaSquareCard` is the poster card with square sizes). Every card's marks come from `PneumaCardMarks`, placed from the card's width.
* The tab bar is `PneumaTab` buttons, the six movable slots `PneumaLibraryTab` with their slot number. Library grids are `PneumaLibraryGrid`, one per slot plus grid 7.
* Text fields are `PneumaEditField` and spinners `PneumaSpinner`.
* Home's row expressions compare the focused row with `Pneuma.Home.First`, `.Last` and `.BeforeLast`, which the service publishes. Never test every row in a condition.
* Every text button is `PneumaButton` and every icon button is `PneumaRoundButton`. Position and navigation go inside the call.
* The choice list is `PneumaChoiceList` (Kodi's lists 3 and 6). The Live guide's heading is `PneumaGuideHeading`, on Home and in the guide window.
* Use a named color from `colors/defaults.xml`, never a hex value. Python-drawn controls are the exception, and `guide.py` says which names it copies.
* Every dynamic list's content ends in `$VAR[PneumaRefresh]`, so the helper can reload it after a change. Home rows instead pass `refresh` with their own `Pneuma.Refresh.<key>`, so each reloads alone.
* Read item data from `ListItem.Property(pneuma.*)`, which the helper sets on every item. Never rebuild a line of facts in XML.
* Never put `$VAR[...]` inside a condition. Write an `<expression>` instead.
* Control ids: 9000s the tab bar (9011 to 9016 the movable tabs), 2000s home rows (2101 to 2117, from `home_rows.py`) and the hero (2040, its buttons 2050), 3000s the library grids, 4000s search, 5000s the signed-out welcome, 6000s settings, 7000s Libraries, 90 to 230 the detail page, 600s to 800s the player.
* Playback starts through `source.start`, which passes `noresume`: Pneuma's own Resume and start-over buttons choose the position, so Kodi never asks too.
* Home rows reload only when the server's answer changes. `sync_rows` in the service compares a fingerprint per row and bumps only that row's `Pneuma.Refresh.<key>`, since a reload empties a row and flickers.
* Pneuma's menu replaces Kodi's context menu only on a Pneuma card (`PneumaOwnMenu`). Any other menu, such as one Kodi or an add-on opens, shows as it is.
* Kodi's Configure skin (`SkinSettings.xml`) opens Pneuma's Settings tab. Pneuma's settings live there, never in Estuary's skin settings.
* Run `xmllint --noout` on every file you touch.

## Python

* Python 3 and the standard library only. No `requests`, so the helper adds no dependency beyond JellyCon.
* Write for Python 3.8, the one Kodi 21 for Windows and Xbox brings before 21.3. Nothing newer, such as `hashlib`'s `usedforsecurity` or `str.removeprefix`. Test Skin checks it.
* Use Kodi's `InfoTagVideo` setters, never `setInfo`.
* A failed Jellyfin call returns an empty row and logs at debug level. A plugin run never raises into Kodi.
* A background thread catches everything it can raise and puts the screen back with an error. One that dies leaves the screen waiting forever.
* Comments say why, never what.

## Inside Kodi

Kodi runs every plugin path in a fresh Python process, and a skin can open ten of them at once.

### Plugin Runs

* A row run makes one Jellyfin call. Fetch more only for a click, never for a listing.
* Cache every listing in the helper's profile for five minutes. The key is the request alone; `actions.refresh` clears the cache when something changes.
* Lists ask for `FIELDS` only. Fields only a detail page shows go in `DETAIL_FIELDS`.
* Image widths are the size drawn at 1080p. `Jellyfin.image` scales them by Settings → Appearance → Image quality.
* Always end a listing with `endOfDirectory`, even on failure, or Kodi waits on it.

### The Service

* Up and Back from a tab's body go to `$VAR[PneumaTabButton]`, the tab's own button. Never send them to the grouplist 9000, which can land on another tab.
* A texture's `diffuse` mask is cropped with the picture under `aspectratio` scale, which rounds corners unevenly. Cards stretch a picture close to their shape and keep any other whole, from the `pneuma.fit.*` properties.
* Kodi can't test a `$VAR` with `String.IsEmpty`. Write an expression with the same conditions instead.
* Python-drawn images ignore a texture's border, and a drawn label keeps its color. The guide builds a cell from two rounded caps and a middle, and lays dark text over the focused cell.
* The service's loop only reads and writes GUI state: every 0.15 seconds for the hero and backdrop, every 0.6 seconds for what's playing, every 10 seconds for the sign-in. The Search tab's rows follow `Pneuma.Search.Query`, which the loop sets once typing pauses. Anything that calls the server is a job for its worker thread (`schedule`), so a slow request never stalls focus.
* The hero reads only the focused title's id while focus moves, and its other fields once focus settles.
* From its own buttons the hero reads the first row's card, so it follows the row when the row reloads. While that row is empty mid-reload the hero holds what it shows, or its buttons would hide from under focus.
* `actions.refresh` is what follows any change on the server. It clears the cache, reloads the grid on screen by changing its address, and empties the hidden grids, which load again when their tab opens. Pages and the Libraries list reload through `$VAR[PneumaRefresh]`. Library grids never use that variable, or every one of them would reload at once.
* A card's `onclick` passes its kind (`type=`), so opening it needs no request to learn what it is.
* A settings switch flips at the press too: the row carries `pneuma.flip` (its key and the list's revision), the press writes that to `Pneuma.Setting.Flip`, and the row draws the opposite of what it was listed with until the list comes back at its next revision.
* Every press is answered before any request is made. A card's first `onclick` sets `Pneuma.Opening` to its id, in the skin, so the card dims under a spinner before the helper has even started. `open_details` fills the page from the focused card and opens it, then asks the server and fills in the rest, with `Pneuma.Details.Loading` set in between. `toggle` flips the button's property first and tells the server after. `play` sets `Pneuma.Player.Loading` first.
* Where JellyCon has a setting, Pneuma reads JellyCon's and keeps none of its own: the server, the saved users and their sign-ins, the certificate check, the request timeout (`http_timeout`), silenced connection errors (`suppressErrors`), the device name, and every Playback and Skip segments row. Pneuma's own skin settings are only for what JellyCon has no setting for: Home's rows, tabs, the accent, marks and image quality.
* Pneuma passes the title's default audio and subtitle streams in the play path (`default_tracks`), so JellyCon never asks for them when it transcodes. The player's pickers list the server's streams for a transcoded title and start it again with the pick.
* A focused list item is a second copy of the card. Its picture takes `fade` 0, or the placeholder flashes under it on every move.
* Rows are checked after playback, when JellyCon's `jellycon_widget_reload` changes (its server connection heard of a change), after a change in Pneuma, and every 10 minutes.
* The Live preview is drawn once an hour, when its listing is five minutes old, or after Home loads. In between only the now line moves.
* Waiting on the skin goes through `ui.wait_for` and `ui.focus`. Writing properties goes through `ui.set_props`, which writes only what changed.
* Pneuma's requests sign as JellyCon's client and device, so the server sees one Kodi.
* Never block in a player callback. Set a property and return.

### JellyCon

* Pneuma and JellyCon share one sign-in and one set of playback options. Only `signin.py` writes JellyCon's server, user and `auth.json`, in JellyCon's own format. Only `settings.py` writes JellyCon's settings, through `xbmcaddon`.
* Send JellyCon's device id, so the server sees one device.
* Playback is always JellyCon's `mode=PLAY` path. The helper never plays a stream itself.

### Images

* Ask Jellyfin for images at the size the card draws, through `maxWidth`. Never load an original backdrop into a card.
* Mark every remote texture `background="true"`, so Kodi loads it off the GUI thread.

## Kodi Traps

* A builtin splits what it is given at each comma, so `Skin.SetString(name,a,b)` saves `a`. Save a skin string with `ui.set_skin_string`, which quotes the value.
* A `WindowXML` or `WindowXMLDialog` keeps control ids under 10 for buttons of Kodi's own. A list with id 3 never reaches `onClick`. Give a helper window's controls ids from 100.
* Esc on a keyboard is Kodi's "previous menu", which `<onback>` never sees. `settings.keymap` maps it to Back on Home.
* JellyCon stops whatever plays before it handles any request, `action=add_to_playlist` included. Pneuma's queue is built while nothing plays.
* `$ADDON[script.pneuma.helper n]` in a window reads strings Kodi loaded as it started, so a string added since then shows empty until Kodi restarts.

## Checklist

* [ ] New names carry the `Pneuma` or `pneuma_` prefix.
* [ ] `xmllint` passes on every XML file touched.
* [ ] `python3 -m py_compile` passes on every Python file touched.
* [ ] The change was seen in the dev Kodi, per [testing.md](testing.md).
