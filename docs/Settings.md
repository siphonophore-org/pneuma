# Settings

Open **Settings** on the tab bar. Kodi's **Settings → Interface → Configure skin** opens the same page.

Rows marked *JellyCon* change JellyCon's own setting, so the change shows in JellyCon's settings too. The rest are Pneuma's.

![Settings](screenshots/pneuma/settings.jpg)

## Account

| Row | Does |
| :--- | :--- |
| **Server** | Opens sign-in at the server step, to sign in to another server. |
| **Signed in as** | Opens sign-in at **Who's watching?**, to switch user. |
| **Device name** | The name this Kodi shows under in Jellyfin's dashboard. Starts as Kodi's own device name, set in Kodi under **Settings → Services → General**. *JellyCon* |
| **Allow new accounts on this device** | On, sign-in offers **Someone else** and **Quick Connect**. Off, only the people already signed in on this Kodi show. With no one signed in here, both show either way. |
| **Refresh from server** | Reads every row and page again from the server. |
| **Sign out** | Asks first, then signs out. |

## Home

A switch for each Home row: **Continue watching**, **Next up**, and **Recently added** movies, shows, music, books, collections, music videos and home videos. All are on by default.

**Plot on Home** shows the focused title's plot in the hero.

**Change row order** opens the reorder menu on Home's rows. Select picks a row up, Up and Down carry it, and Select puts it down. Home follows each move.

## Libraries

| Row | Does |
| :--- | :--- |
| **Sort libraries by** | How library tabs and grids sort: **Name**, **Date added**, **Release date** or **Rating**. |
| **Change tab order** | Opens the reorder menu on the library tabs and Live that are on. Select picks a tab up, Up and Down carry it, and Select puts it down. It needs two tabs on. |
| One switch per library | Shows or hides the library's tab. Live has a switch when the server has Live TV. The tab bar holds the first six that are on. |

## Appearance

| Row | Does |
| :--- | :--- |
| **Accent color** | The color of progress, badges, toggles and focus. Purple by default. Everything recolors in place. |
| **Image quality** | **Low**, **Standard**, **High** or **Original** art. High suits a 4K screen. Low loads fastest. |
| **Backdrops in rows and libraries** | Off keeps the backdrop to Home's hero and first row, with black behind everything else. |
| **Titles under posters** | The title and year under each poster. |
| **Watched marks** | The check on watched titles. |
| **Unwatched marks** | The unwatched count or accent corner. |
| **Favorite marks** | The heart on favorites. |
| **Progress bars** | The bar on partly watched titles. |

## Playback

Every Playback row is *JellyCon*.

| Row | Does |
| :--- | :--- |
| **Max streaming quality** | The highest bitrate before the server transcodes. |
| **Play files from their path** | Plays a file straight from its path, such as a network share Kodi can reach, instead of streaming it from the server. |
| **Play AV1 directly** | Off, the server converts AV1 video to a format every device plays. Turn it on when this device decodes AV1. Off on a fresh install. |
| **Play H.265 directly** | Off, the server converts H.265 video, which costs the server more work and drops HDR. Turn it on when this device decodes H.265. Off on a fresh install. |
| **Jump back when resuming** | How far before the resume point playback starts. |
| **Up next before the end** | How long before an episode ends the Up next card shows. Off shows it once the episode ends. |
| **Ask before the next episode** | On, the Up next card asks. Off, the next episode plays on its own. |
| **Pick external subtitles** | When to ask which subtitle file to load: **Never**, **When there are several** or **Always**. |
| **Cinema intros** | Plays the server's cinema intros before a movie. |
| **Remote control** | On, other Jellyfin apps can pick this Kodi under **Play on** and control what it plays. A change takes effect the next time Kodi starts. |

## Skip Segments

One row each for **Intros**, **Recaps**, **Credits**, **Previews** and **Commercials**, set to **Ask**, **Skip automatically** or **Don't skip**. *JellyCon*

Skipping needs the server to know each title's segments, such as from the Intro Skipper plugin.

## System

| Row | Does |
| :--- | :--- |
| **AirPlay** | Lets an iPhone, iPad or Mac send music, photos and some videos to this Kodi. It uses Kodi's own AirPlay, which has no screen mirroring or AirPlay 2. The row shows only where Kodi has AirPlay. |
| **AirPlay password** | Shows while AirPlay is on. Sets a password that devices ask for before they send, or changes or removes it. |
| **Kodi settings** | Opens Kodi's own settings. |
| **More JellyCon settings** | Opens JellyCon's full settings. |
| **System info** | Opens Kodi's system info. |
| **Power** | Opens Kodi's power menu. |
