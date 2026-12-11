# Pneuma

A clean, Swiftfin-style Kodi skin for Jellyfin. Home rows and detail pages come straight from your Jellyfin server through [JellyCon](https://github.com/jellyfin/jellycon), with no library scan.

## What It Does

* **First start.** Pneuma's own sign-in: type your server address or pick one found on your network, choose who's watching, then sign in with a password or Quick Connect. The sign-in is saved into JellyCon, so the two add-ons share it.
* **Home in rows.** **Continue watching**, **Next up**, then recently added **movies**, **shows** (led by the show with the newest episode), **music**, **books**, **collections**, **music videos** and **home videos** from every library. Each row has a switch under **Settings → Home**. A row shows only once it has titles, so the first row with titles is the top of Home. Above the rows, the hero shows the focused title's backdrop, logo, facts and plot once focus rests on it, with the same buttons as a title's page: **Play** or **Resume**, then start over, watched, favorite, shuffle and trailer. From the tab bar, the hero shows the title Down lands on, so the rows never move. Past the first row, the focused row moves up under the tabs. Near a row's end, the row stops scrolling and focus moves right, and Right from the last title loops back to the first.
* **A tab for each library.** Movie and show libraries each get a tab along the top, and any other library, or Live, can join them, up to six tabs. Turn each on or off under **Settings → Libraries**, and use **Change tab order** there to move them, Live included. A tab is a grid of posters, or square cards for music and playlists, with a letter bar on the right that shows only titles starting with that letter. Pick the lit letter again to see everything. Up and Back from a tab's titles always land on that tab, and a spinner holds the screen while a tab loads.
* **Libraries.** Every library on the server. Each opens right there in a grid with the letter bar, and Back returns to Libraries: square cards for music and playlists, posters for the others. Collections, playlists and albums open in the same grid, and Back goes up one level. Tracks play, and books stay in the Jellyfin app. Albums, collections and playlists on Home and in search open the same way, and Back returns to the card they opened from. Live TV lists its channels with what each is showing, and a channel plays.
* **Live tab.** When the server has Live TV, a **Live** tab can be switched on under **Settings → Libraries**. It shows the guide: channels down the side and programs across a time line, with a line at the current time. Down moves into the guide, and Up from the first channel returns to the tab bar. The focused program's title, time, episode and overview sit above the grid. Enter on a program that's on now plays its channel.
* **Search.** A full-width bar, with results that fill when typing pauses, in one row each for movies, shows and episodes.
* **Poster marks.** A check once watched, the unwatched episode count or an accent corner, a heart on favorites, and a bar for partly watched titles. Each can be turned off under **Settings → Appearance**, along with titles under posters.
* **Backdrops.** The focused title's backdrop fills the screen. Turn off **Settings → Appearance → Backdrops in rows and libraries** to keep it to Home's hero and first row, with black behind everything else.
* **Image quality.** **Settings → Appearance → Image quality** picks Low, Standard, High or Original art. High suits a 4K screen; Low loads fastest.
* **Title menu.** The context menu key on any Pneuma title opens **Play** or **Resume**, **Mark movie as watched** or **Mark movie as unwatched** (naming the movie, show, season or episode), **Mark movie as favorite** or **Remove movie from favorites**, **Play trailer**, and **Shuffle show**, **Shuffle season**, **Shuffle album** or **Shuffle playlist**. **Play** on a season plays its first unwatched episode, and on an album or playlist plays it from its start.
* **Settings.** One place for Pneuma and JellyCon: account, Home rows, libraries and tabs, appearance, playback, segment skipping and system. Playback and skipping options are JellyCon's own settings, so a change here is a change in JellyCon. Kodi's own settings stay in Kodi, and its **Configure skin** opens this page.
* **Player.** The title or its logo, a seek bar that marks intros, recaps and credits, the time left and when it ends. Play and pause sits in the middle between back 10 and forward 30 seconds, with subtitles, audio, chapters and settings on the right and stop on the left. Previous and next show beside them when the title has chapters or sits in a queue. Up from the buttons moves to the seek bar, where Left and Right scrub. Leaving the player stops the video. The skip button names the segment it skips, such as **Skip intro** or **Skip credits**, and **Up next** shows the next episode's still.
* **Music and audiobooks.** The cover beside the title, artist and album, a seek bar with times, and what plays next. Buttons for previous, back 10 seconds, play and pause, forward 30 seconds, next, shuffle, repeat, chapters and stop.
* **Detail pages.** Logo, facts and plot, then **Play**, or **Resume** with how far in and the time left under it. Round buttons follow for start over, watched, favorite, shuffle for shows, and the trailer, named under the row as you focus them. YouTube trailers need Kodi's YouTube add-on, which Kodi offers to install. Seasons, episodes, cast and similar titles sit below, opened at the season and episode Play starts. Moving down into the rows fades the title block and keeps the buttons at the top. Enter on a season or an episode opens its own page, where watched and favorite mark just that season or episode, and a season's **Play** starts its first unwatched episode. Back returns to the page before.
* **Live data.** Everything is read from the server as you browse, so it always matches your other Jellyfin apps.
* **Plays through JellyCon.** Resume points, progress and transcoding stay JellyCon's job.

## The Two Add-ons

| Add-on | Does |
| :--- | :--- |
| `skin.pneuma` | The skin. Home, the detail page, the player and its dialogs are Pneuma's own. Other dialogs build on Estuary in Pneuma's look. |
| `script.pneuma.helper` | Fills Pneuma's rows and pages from the server. Runs sign-in and settings, and saves both into JellyCon, so the two add-ons share one sign-in. |

## Docs

The full guide, from a fresh Kodi to every setting, is at [kodi.siphonophore.org](https://kodi.siphonophore.org). Its source is in [docs/](docs/index.md), built with MkDocs; see [docs/Develop.md](docs/Develop.md).

## Install

Pneuma installs from the Siphonophore repository, which brings JellyCon along and keeps everything up to date.

1. In Kodi, turn on **Settings → System → Add-ons → Unknown sources**.
2. In **Settings → File manager**, add the source `https://kodi.siphonophore.org/repo/`.
3. In the Add-on browser, use **Install from zip file** on `repository.siphonophore.zip` from that source.
4. Use **Install from repository → Siphonophore → Look and feel → Skin → Pneuma**. JellyCon and Pneuma Helper install with it.
5. Switch to Pneuma when Kodi asks. Sign-in opens on its own.

[Installation](https://kodi.siphonophore.org/Installation/) walks through every step with screenshots. Pneuma targets Kodi 21.

## Develop

`dev/` runs Kodi in Docker with a virtual screen you open in a browser, so nothing is installed on your machine. See [skills/testing.md](skills/testing.md).

```bash
cd dev && docker compose up -d --build
```

Then open http://localhost:8080/pneuma.html. Arrows move, Enter selects, holding Enter opens the menu and Backspace goes back, like a remote.

The guides in [skills/](skills/) cover code, style, testing and release.

## The Name

The [pneumatophore](https://en.wikipedia.org/wiki/Pneumatophore_(Cnidaria)) is the gas-filled float on top of a siphonophore such as the Portuguese man o' war. It is the part above the water, the part you see.

## Credits

Pneuma's other windows start from Estuary, Kodi's default skin. See [skin.pneuma/ESTUARY.md](skin.pneuma/ESTUARY.md).
