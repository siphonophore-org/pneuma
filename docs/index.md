# Pneuma

![Pneuma](https://raw.githubusercontent.com/siphonophore-org/siphonophore/main/brand/pneuma/logo.svg){ width="96" }

Pneuma is a clean, Swiftfin-style Kodi skin for Jellyfin. Home rows, library tabs and detail pages come straight from your Jellyfin server through [JellyCon](https://github.com/jellyfin/jellycon), with no Kodi library scan.

Pneuma runs on Kodi 21 with Jellyfin 12.

![Pneuma's Home](screenshots/pneuma/home.jpg)

## How It Works

Pneuma is two Kodi add-ons that work as one.

| Add-on | Does |
| :--- | :--- |
| `skin.pneuma` | The skin. Home, the detail page, the player and its dialogs are Pneuma's own. Other dialogs build on Estuary, Kodi's default skin, in Pneuma's look. |
| `script.pneuma.helper` | Fills Pneuma's rows and pages from the server. Runs sign-in and settings, and saves both into JellyCon, so the two add-ons share one sign-in. |

JellyCon plays everything. Resume points, progress, transcoding and segment skipping stay JellyCon's job, so what you watch in Pneuma shows in every other Jellyfin app.

## What You Get

* **Sign-in.** Type your server address or pick one found on your network, choose who's watching, then sign in with a password or Quick Connect. See [Sign In](SignIn.md).
* **Home in rows.** Continue watching, Next up, then recently added movies, shows, music, books, collections, music videos and home videos. Above the rows, the hero shows the focused title with its buttons.
* **A tab for each library.** Each library gets a tab of posters with a letter bar. Live TV gets a guide.
* **Search.** Results fill when typing pauses, in rows for movies, shows and episodes.
* **Detail pages.** Logo, facts, plot and buttons with a choice of audio and subtitles, then seasons, episodes, cast and similar titles.
* **A player of its own.** Segment marks on the seek bar, Skip intro and Skip credits, Up next, a sleep timer and playback info.
* **One settings page.** Pneuma's own settings and JellyCon's playback settings in one place. See [Settings](Settings.md).

See [Browsing](Browsing.md) and [Playback](Playback.md) for the full tour.

## Requirements

* Kodi 21 (Omega).
* A Jellyfin server.
* JellyCon, which installs with Pneuma from the Siphonophore repository.

Next: [Installation](Installation.md).
