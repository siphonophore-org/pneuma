# Playback

JellyCon plays everything Pneuma starts. It reports progress to the server, so resume points match your other Jellyfin apps, and it decides between direct play and transcoding. Playback options sit under [Settings → Playback](Settings.md#playback).

## Video Player

Pressing Play fades the screen to black with a spinner until the first frame shows, so a slow start never looks like nothing happened.

A title starts with the audio and subtitles your Jellyfin user prefers, or the ones picked on its page, with no questions first. Change either from the player's **Audio** and **Subtitles** buttons. When the server is transcoding, picking another track starts the title again from the same moment with that track.

The title or its logo sits at the top, with a seek bar that marks intros, recaps and credits, the time left and when it ends. With the seek bar focused, a picture travels along the bar to show where it is, when the server has made scrub thumbnails for the title (Jellyfin calls them trickplay images) and Kodi has its Pillow module.

| Button | Does |
| :--- | :--- |
| Stop | On the left. Stops and returns to where you were. |
| Previous | Goes back a chapter, or to the title before this one in a queue. Shows when there is one. |
| Back 10 | Jumps back 10 seconds. |
| Play and pause | In the middle. |
| Forward 30 | Jumps forward 30 seconds. |
| Next | Goes on a chapter, or to the next title in a queue. Shows when there is one. |
| Subtitles | Picks a subtitle track. **Subtitle settings** at the end opens Kodi's subtitle settings. |
| Audio | Picks an audio track, named by language, codec and channels, such as English · AC3 · 5.1. **Audio settings** at the end opens Kodi's audio settings. |
| Chapters | Jumps to a chapter. |
| Settings | Opens Kodi's video settings. |

Up from the buttons moves to the seek bar, which grows thicker. Left and Right scrub from there, and Select plays or pauses.

Back closes the buttons, and Back again leaves the player. Leaving the player stops the video, so nothing plays on behind Home.

### Options

The options button at the right of the controls opens:

| Option | Does |
| :--- | :--- |
| **Playback speed** | 0.75x to 2x. Kodi changes speed only for streams it plays in sync with the display, and says so when it can't. |
| **Quality** | **As it is**, or a bitrate the server converts the title to fit. The title starts again from the same moment. |
| **Queue** | What's queued behind the title playing, such as the rest of a playlist or the queue built from the [title menu](Browsing.md#title-menu). Enter on another plays it. |
| **Sleep timer** | Stops playback after 15 to 120 minutes, or **When this title ends**. **Off** cancels it. |
| **Playback info** | How the title reaches this Kodi: **Direct play**, **Direct stream** or **Transcode**, why the server converts it, and the video and audio being sent. |
| **Picture settings** | Kodi's own video settings. |

The previous and next buttons move by chapter when the title has chapters, and otherwise through the queue.

## Skipping Segments

When the server knows a title's segments, such as from the Intro Skipper plugin, a skip button shows at the bottom right while one plays, rising above the player's controls when they show, named for what it skips: **Skip intro**, **Skip recap**, **Skip credits**, **Skip preview** or **Skip ad**. Whether Pneuma asks, skips on its own or does nothing is set per segment under [Settings → Skip segments](Settings.md#skip-segments).

## Up Next

The **Up next** card shows the next episode's still, with **Play now** and **Hide**. When it shows is up to two rows under [Settings → Playback](Settings.md#playback):

* **Up next before the end** shows the card that long before an episode ends. Off, the default, shows it only once the episode ends.
* **Ask before the next episode** decides what happens when an episode ends. On, the card asks. Off, the next episode plays on its own.

## Resuming

**Resume** starts where you left off, less the **Jump back when resuming** time. **Start over** starts from the beginning. When JellyCon starts a title another way, such as from its own add-on, it asks whether to resume.

## Music and Audiobooks

The cover sits beside the title, artist and album, with a seek bar, times and what plays next. Buttons for previous, back 10 seconds, play and pause, forward 30 seconds, next, shuffle, repeat, chapters and stop.

## First Start

A fresh install starts with the safest playback options: the server converts AV1 and H.265 video, and files play through the server and not from their path. Once playback works, turn on what the device handles under **Settings → Playback**.
