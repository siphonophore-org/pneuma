# Troubleshooting

## Kodi Went Back to Estuary

After a skin switch, Kodi asks to keep the skin and goes back if no one answers within a few seconds. Pick **Pneuma** again under **Settings → Interface → Skin**, and pick **Yes** when Kodi asks.

## Sign-In Didn't Open

Pick **Sign in** on the signed-out screen. If Home shows rows, someone is already signed in. See **Settings → Account**.

## Couldn't Reach the Server

Check the address from another device on the same network. Include the port when the server isn't behind a reverse proxy, such as `192.168.1.20:8096`, and `https://` when it uses a certificate.

## Rows Are Empty or Out of Date

Rows update on their own as the server changes. To read everything again at once, pick **Settings → Account → Refresh from server**. A row shows only once it has titles, and a row turned off under **Settings → Home** stays hidden.

## Skip Intro Never Shows

Skipping needs the server to know each title's segments, such as from the Intro Skipper plugin. Check the segment's row under **Settings → Skip segments** isn't **Don't skip**.

## The Picture Froze While Playing

If the picture stops while the time keeps counting, stop the title and pick **Resume**. This can follow Kodi reloading the skin during playback, which it does after updating Pneuma or after a change under **Settings → Interface → Skin**. On some devices Kodi's video output doesn't recover from that until playback starts again.

## Trailers Don't Play

YouTube trailers need Kodi's YouTube add-on. Kodi offers to install it the first time you play one.

## A Title Plays at Low Quality

Raise **Settings → Playback → Max streaming quality**. The server transcodes anything above it.

## Logs

Kodi writes `kodi.log` to its log folder, which differs by device. See [Kodi's log file guide](https://kodi.wiki/view/Log_file). Most of Pneuma's lines are debug lines, so turn on **Enable debug logging** under Kodi's **Settings → System → Logging** first. Pneuma's lines start with `[Pneuma]`.

## AirPlay Doesn't Find This Kodi

Check **Settings → System → AirPlay** is on, and that the phone and Kodi are on the same network. Kodi finds its way onto the network through Avahi on Linux and Bonjour on Windows, so AirPlay needs one of them running. LibreELEC and CoreELEC run Avahi already. Screen mirroring and AirPlay 2 don't work with Kodi.
