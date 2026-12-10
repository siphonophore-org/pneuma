# Pneuma

A clean, Swiftfin-style Kodi skin for Jellyfin. Home rows and detail pages come straight from your Jellyfin server through [JellyCon](https://github.com/jellyfin/jellycon), with no library scan.

## What It Does

* **First start.** Pneuma's own sign-in: type your server address or pick one found on your network, choose who's watching, then sign in with a password or Quick Connect. The sign-in is saved into JellyCon, so the two add-ons share it.
* **Home in rows.** **Continue watching**, **Next up** and **Recently added** for each library. With the tab bar focused, the rows sit right under the tabs. Move into a row and the focused title's backdrop and logo come up above it. Past the first row, the focused row moves up under the tabs, and the last row never scrolls past the end. A row shows only once it has titles.
* **A tab for each library.** Every library, apart from Jellyfin's Collections view, is a poster grid, one tab along the top, with a letter bar on the right that shows only titles starting with that letter. Pick the lit letter again to see everything.
* **Libraries.** Every library on the server. Each opens right there in a grid with the letter bar, and Back returns to Libraries: square cards for music, playlists and channels, posters for the others. Collections, playlists and albums open in the same grid, and Back goes up one level. Tracks and channels play, and books stay in the Jellyfin app.
* **Search.** A full-width bar, with results that fill as you type, in one row each for movies, shows and episodes.
* **Settings.** One place for Pneuma and JellyCon: account, Home rows, libraries, playback, segment skipping and system. Playback and skipping options are JellyCon's own settings, so a change here is a change in JellyCon.
* **Player.** The title or its logo, a seek bar that marks intros, recaps and credits, the time left and when it ends. Buttons for back 10 seconds, play and pause, forward 30 seconds, chapters, subtitles, audio and video settings. **Skip intro** and **Skip credits** name the segment they skip, and **Up next** shows the next episode's still.
* **Detail pages.** Logo, facts, plot, **Resume** with the time left, **Start over**, watched and favorite toggles, seasons, episodes, cast and similar titles. Moving down into the rows fades the title block and keeps the buttons at the top.
* **Live data.** Everything is read from the server as you browse, so it always matches your other Jellyfin apps.
* **Plays through JellyCon.** Resume points, progress and transcoding stay JellyCon's job.

## The Two Add-ons

| Add-on | Does |
| :--- | :--- |
| `skin.pneuma` | The skin. Home, the detail page, the player and its dialogs are Pneuma's own. Other dialogs build on Estuary in Pneuma's look. |
| `script.pneuma.helper` | Fills Pneuma's rows and pages from the server. Runs sign-in and settings, and saves both into JellyCon, so the two add-ons share one sign-in. |

## Install

1. Install JellyCon from the [Jellyfin Kodi repository](https://kodi.jellyfin.org). Pneuma signs it in for you.
2. Build the zips with `tools/package.sh`.
3. In Kodi, install `script.pneuma.helper` and then `skin.pneuma` with **Install from zip file**.
4. Pick **Pneuma** in **Settings → Interface → Skin**. Sign-in opens on its own.

Pneuma targets Kodi 21.

## Develop

`dev/` runs Kodi in Docker with a virtual screen you open in a browser, so nothing is installed on your machine. See [skills/testing.md](skills/testing.md).

```bash
cd dev && docker compose up -d --build
```

Then open http://localhost:8080/pneuma.html. Arrows move, Enter selects and Backspace goes back, like a remote.

The guides in [skills/](skills/) cover code, style, testing and release.

## The Name

The [pneumatophore](https://en.wikipedia.org/wiki/Pneumatophore_(Cnidaria)) is the gas-filled float on top of a siphonophore such as the Portuguese man o' war. It is the part above the water, the part you see.

## Credits

Pneuma's other windows start from Estuary, Kodi's default skin. See [skin.pneuma/ESTUARY.md](skin.pneuma/ESTUARY.md).
