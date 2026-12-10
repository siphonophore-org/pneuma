# Pneuma

A clean, Swiftfin-style Kodi skin for Jellyfin. Home rows and detail pages come straight from your Jellyfin server through [JellyCon](https://github.com/jellyfin/jellycon), with no library scan.

## What It Does

* **Home in rows.** **Continue watching**, **Next up** and **Recently added** for each library, under a full-bleed backdrop with the focused title's logo. Past the first row, the hero steps aside and the focused row moves up under the tabs.
* **A tab for each library.** Every library, apart from Jellyfin's Collections view, is a poster grid, one tab along the top, with a letter bar on the right that shows only titles starting with that letter. Pick the lit letter again to see everything.
* **Libraries.** Every library on the server. Movies and Shows open their tabs. The rest open in a grid with the letter bar: square cards for music, playlists and channels, posters for the others. Collections, playlists and albums open in the same grid, and Back goes up one level. Tracks and channels play, and books stay in the Jellyfin app.
* **Search.** A full-width bar, with results that fill as you type, in one row each for movies, shows and episodes.
* **Settings.** Pneuma's own options for Home and the libraries come first, then JellyCon, then Kodi.
* **Detail pages.** Logo, facts, plot, **Resume** with the time left, **Start over**, watched and favorite toggles, seasons, episodes, cast and similar titles.
* **Live data.** Everything is read from the server as you browse, so it always matches your other Jellyfin apps.
* **Plays through JellyCon.** Resume points, progress and transcoding stay JellyCon's job.

## The Two Add-ons

| Add-on | Does |
| :--- | :--- |
| `skin.pneuma` | The skin. Home and the detail page are Pneuma's own. Dialogs and the player build on Estuary. |
| `script.pneuma.helper` | Reads the server and sign-in JellyCon has saved, and fills Pneuma's rows and pages. It never asks for a password. |

## Install

1. Install JellyCon from the [Jellyfin Kodi repository](https://kodi.jellyfin.org) and sign in.
2. Build the zips with `tools/package.sh`.
3. In Kodi, install `script.pneuma.helper` and then `skin.pneuma` with **Install from zip file**.
4. Pick **Pneuma** in **Settings → Interface → Skin**.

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
