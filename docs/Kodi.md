# Pneuma and Kodi

Pneuma is a Kodi skin, so it follows Kodi's way of doing things and leaves Kodi's own jobs to Kodi.

## What Pneuma Owns

* **Its windows.** Home, the detail page, the player, sign-in, the guide, and the dialogs for resuming, skipping and Up next.
* **Its settings page.** Pneuma's own settings, and the JellyCon settings Pneuma uses, in one place. Kodi's **Settings → Interface → Configure skin** opens it, as Kodi does for every skin.
* **The title menu.** The context menu on Pneuma's own titles.

## What Kodi Keeps

* **Kodi's settings.** Display, audio, subtitles, languages, network and add-ons stay in Kodi's settings, which open from Pneuma's **Settings → System → Kodi settings** or the **Kodi settings** button on the signed-out screen. Their sections, rows and switches look like Pneuma's own settings.
* **AirPlay.** Pneuma's **Settings → System → AirPlay** switches Kodi's own AirPlay and its password, the same switches as Kodi's **Settings → Services → AirPlay**. Turning AirPlay on also turns on Zeroconf, which lets devices find this Kodi.
* **Track pickers.** The subtitle and audio pickers end with **Subtitle settings** and **Audio settings**, which open Kodi's own.
* **Other dialogs.** Kodi's own screens, such as the keyboard, confirmations, the add-on browser, the file manager and its settings, keep Estuary's layout in Pneuma's look: a flat dark page, the clock where Home has it, and focus that turns white with dark text.
* **The context menu everywhere else.** Outside Pneuma's titles, the context menu key opens Kodi's own menu.
* **Keys.** Pneuma uses Kodi's standard keys. A remote or keyboard mapped for Kodi works unchanged. Pneuma adds one keymap, `keymaps/pneuma.xml` in Kodi's userdata, which makes Esc act as Back on Home, in any skin. Pneuma's helper writes the file again each time Kodi starts.

## What JellyCon Keeps

JellyCon plays everything. It reports progress to the server, resumes, picks between direct play and transcoding, and skips segments. It also answers other Jellyfin apps that pick this Kodi under **Play on**. Pneuma's Playback and Skip segments rows are JellyCon's settings, so changing one changes JellyCon. Anything else lives under Pneuma's **Settings → System → More JellyCon settings**.

Pneuma reads the server directly to draw its rows and pages, using JellyCon's sign-in. It never asks for a password of its own after sign-in.

## Versions

Pneuma targets Kodi 21 (Omega). It needs JellyCon from the Jellyfin Kodi repository.

## Going Back to Estuary

Open **Settings → Interface → Skin** and pick **Estuary**. Pneuma's helper goes quiet while another skin is in use, and wakes when Pneuma is picked again.
