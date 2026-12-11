"""What the player screens need that Kodi doesn't know: the title's logo, its media segments
for the seek bar and the skip button, and the next episode for Up next.

JellyCon plays the item and publishes it as now_playing. This reads that and fills
Window(Home) properties named Pneuma.Player.*.
"""
import json

import xbmc
import xbmcgui

from resources.lib import items
from resources.lib.items import TICKS_PER_SECOND
from resources.lib.ui import HOME, set_props
from resources.lib.jellyfin import Jellyfin
from resources.lib.source import NO_SUBTITLES, TRACKS, default_tracks, play_path, start

NOW_PLAYING = "plugin.video.jellycon-now_playing"
PREFIX = "Pneuma.Player."
PROPERTIES = ("Id", "Logo", "Title", "Subtitle", "Segments", "Skip",
              "Next.Image", "Next.Title", "Next.Subtitle")
# The skip button names the segment it skips.
SKIP_TEXT = {"Intro": 32300, "Recap": 32301, "Outro": 32302, "Preview": 32303, "Commercial": 32304}


def _set(name, value):
    set_props(PREFIX, {name: value})


def _subtitle(item):
    if item.get("Type") == "Episode":
        return "  ·  ".join(p for p in (items.episode_code(item), item.get("Name", "")) if p)
    return items.meta_line(item)


class NowPlaying:
    """The service's loop calls tick. A title's details come from the server, so tick only notes
    which title started, and the worker thread loads it."""

    def __init__(self):
        self.item_id = None
        self.wanted = None
        self.segments = []
        self.duration = 0
        self.player = xbmc.Player()

    def clear(self):
        self.item_id, self.wanted, self.segments, self.duration = None, None, [], 0
        for name in PROPERTIES:
            HOME.clearProperty(PREFIX + name)

    def tick(self):
        """Returns whether a title started that the worker should load."""
        if not self.player.isPlayingVideo():
            # JellyCon shows Up next after the episode stops, and the card reads these until it closes.
            if not xbmc.getCondVisibility("Window.IsVisible(PlayNextDialog.xml)"):
                self.clear()
            return False
        try:
            play_data = json.loads(HOME.getProperty(NOW_PLAYING) or "{}")
        except ValueError:
            play_data = {}
        item_id = play_data.get("item_id")
        if not item_id:
            return False
        if item_id != self.item_id:
            if self.wanted and self.wanted[0] == item_id:
                return False
            self.wanted = (item_id, play_data)
            return True
        self.update_segments()
        return False

    def load(self):
        """Loads the title tick noted. Runs on the service's worker thread."""
        if not self.wanted:
            return
        item_id, play_data = self.wanted
        self.clear()
        self.item_id = item_id
        _set("Id", item_id)
        api = Jellyfin()
        if not api.ready:
            return
        item = api.item(item_id)
        if item:
            art = items.art(api, item)
            _set("Logo", art.get("clearlogo", ""))
            _set("Title", item.get("SeriesName") if item.get("Type") == "Episode" else item.get("Name", ""))
            _set("Subtitle", _subtitle(item))
        found = api.get("/MediaSegments/{}".format(item_id), cache=False).get("Items") or []
        self.segments = [(s.get("Type"), s.get("StartTicks", 0) / TICKS_PER_SECOND, s.get("EndTicks", 0) / TICKS_PER_SECOND)
                         for s in found if s.get("Type") in SKIP_TEXT]
        nxt = play_data.get("next_episode") or {}
        if nxt.get("Id"):
            nxt = api.item(nxt["Id"]) or nxt
            art = items.art(api, nxt)
            _set("Next.Image", art.get("landscape") or art.get("fanart", ""))
            _set("Next.Title", nxt.get("SeriesName", ""))
            _set("Next.Subtitle", _subtitle(nxt))

    def update_segments(self):
        if not self.segments:
            _set("Skip", "")
            return
        try:
            position = self.player.getTime()
            if not self.duration:
                self.duration = self.player.getTotalTime()
        except RuntimeError:
            return
        if self.duration and not HOME.getProperty(PREFIX + "Segments"):
            # Percent pairs for the seek bar's ranges control.
            spans = []
            for _, start, end in self.segments:
                spans += ["{:.2f}".format(100 * start / self.duration), "{:.2f}".format(100 * min(end, self.duration) / self.duration)]
            _set("Segments", ",".join(spans))
        current = next((kind for kind, start, end in self.segments if start <= position < end), "")
        _set("Skip", items.text(SKIP_TEXT[current]) if current else "")


def _streams(kind):
    reply = json.loads(xbmc.executeJSONRPC(json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "Player.GetProperties",
        "params": {"playerid": 1, "properties": ["subtitles", "currentsubtitle", "subtitleenabled"] if kind == "subtitle"
                   else ["audiostreams", "currentaudiostream"]},
    })))
    return reply.get("result", {})


# Channel counts read the way Jellyfin writes them. Mono and stereo are string ids.
LAYOUTS = {1: 32327, 2: 32329, 3: "2.1", 6: "5.1", 7: "6.1", 8: "7.1"}


def _language(code):
    """The language's name, such as English for eng, or empty when the track has none."""
    code = (code or "").lower()
    if code in ("", "und"):
        return ""
    return xbmc.convertLanguage(code, xbmc.ENGLISH_NAME) or code.upper()


def _stream_label(stream):
    name = stream.get("name") or ""
    language = _language(stream.get("language"))
    parts = [language, name if name.lower() != language.lower() else ""]
    layout = LAYOUTS.get(stream.get("channels") or 0, "")
    layout = items.text(layout) if isinstance(layout, int) else layout
    # Kodi's name often holds the layout already, such as AAC-LC mono.
    if layout and layout.lower() not in name.lower():
        parts.append(layout)
    if stream.get("isforced"):
        parts.append(items.text(32322))
    label = "  ·  ".join(p for p in parts if p)
    return label or items.text(32323) % (stream.get("index", 0) + 1)


# A transcoded stream carries one audio track and no switchable subtitles, so Kodi has nothing to
# switch between. Its tracks are the server's, and picking one starts the title again from where it is.

def _transcoded():
    """The id of the title playing, when the server is transcoding it."""
    try:
        playing = json.loads(HOME.getProperty(NOW_PLAYING) or "{}")
    except ValueError:
        return ""
    return playing.get("item_id", "") if playing.get("playback_type") == "Transcode" else ""


def _server_tracks(item_id):
    """The title's audio and subtitle streams on the server, and the pair in use."""
    item = Jellyfin().item(item_id)
    source = (item.get("MediaSources") or [{}])[0]
    streams = source.get("MediaStreams") or item.get("MediaStreams") or []
    try:
        started, _, pair = HOME.getProperty(TRACKS).partition(":")
        if started != item_id:
            raise ValueError("another title's tracks")
        audio, subtitle = (int(n) for n in pair.split(","))
    except ValueError:
        audio, subtitle = default_tracks(item) or (None, NO_SUBTITLES)
    return ([s for s in streams if s.get("Type") == "Audio"],
            [s for s in streams if s.get("Type") == "Subtitle"], audio, subtitle)


# How the server's codec names read in a track list. Anything else shows in capitals.
CODECS = {"aac": "AAC", "ac3": "Dolby Digital", "eac3": "Dolby Digital Plus", "truehd": "Dolby TrueHD",
          "dts": "DTS", "flac": "FLAC", "opus": "Opus", "mp3": "MP3", "vorbis": "Vorbis", "pcm_s16le": "PCM",
          "subrip": "SRT", "srt": "SRT", "pgssub": "PGS", "hdmv_pgs_subtitle": "PGS", "ass": "ASS",
          "ssa": "SSA", "dvdsub": "VobSub", "dvd_subtitle": "VobSub", "mov_text": "Text", "webvtt": "WebVTT"}


def _server_label(stream):
    """One of the server's tracks, named as Kodi's own are: language, what sets it apart, format, then
    layout. The server's own title mixes these in an order that changes from track to track."""
    codec = (stream.get("Codec") or "").lower()
    # What sets a track apart comes right after its language, where a long name never cuts it off.
    parts = [_language(stream.get("Language"))]
    said = " ".join((stream.get("Title") or "", stream.get("DisplayTitle") or "")).lower()
    if "commentary" in said:
        parts.append(items.text(32339))
    if stream.get("IsHearingImpaired") or "sdh" in said:
        parts.append(items.text(32340))
    if stream.get("IsForced"):
        parts.append(items.text(32322))
    parts.append(CODECS.get(codec, codec.upper()))
    if stream.get("Type") == "Audio":
        layout = LAYOUTS.get(stream.get("Channels") or 0, "")
        parts.append(items.text(layout) if isinstance(layout, int) else layout)
    label = "  ·  ".join(p for p in parts if p)
    return label or stream.get("DisplayTitle") or items.text(32323) % (stream.get("Index", 0) + 1)


def _restart_with(item_id, audio, subtitle):
    try:
        position = int(xbmc.Player().getTime() * TICKS_PER_SECOND)
    except RuntimeError:
        position = 0
    start(play_path(item_id, position, tracks=(audio, subtitle)))


def _choose_server_subtitles(item_id):
    _, subtitles, audio, current = _server_tracks(item_id)
    labels = [items.text(32321)] + [_server_label(s) for s in subtitles]
    preselect = next((n + 1 for n, s in enumerate(subtitles) if s.get("Index") == current), 0)
    choice = xbmcgui.Dialog().select(items.text(32320), labels, preselect=preselect)
    if choice < 0 or choice == preselect or audio is None:
        return
    _restart_with(item_id, audio, NO_SUBTITLES if choice == 0 else subtitles[choice - 1]["Index"])


def _choose_server_audio(item_id):
    audios, _, current, subtitle = _server_tracks(item_id)
    if not audios:
        return
    preselect = next((n for n, s in enumerate(audios) if s.get("Index") == current), 0)
    choice = xbmcgui.Dialog().select(items.text(32324), [_server_label(s) for s in audios], preselect=preselect)
    if choice < 0 or choice == preselect:
        return
    _restart_with(item_id, audios[choice]["Index"], subtitle)


def choose_subtitles():
    transcoded = _transcoded()
    if transcoded:
        _choose_server_subtitles(transcoded)
        return
    found = _streams("subtitle")
    streams = found.get("subtitles") or []
    current = (found.get("currentsubtitle") or {}).get("index")
    enabled = found.get("subtitleenabled")
    labels = [items.text(32321)] + [_stream_label(s) for s in streams] + [items.text(32325)]
    preselect = (streams.index(next(s for s in streams if s.get("index") == current)) + 1
                 if enabled and current is not None and any(s.get("index") == current for s in streams) else 0)
    choice = xbmcgui.Dialog().select(items.text(32320), labels, preselect=preselect)
    if choice < 0:
        return
    if choice == len(labels) - 1:
        # Kodi's own: delay, size, downloads.
        xbmc.executebuiltin("ActivateWindow(osdsubtitlesettings)")
        return
    player = xbmc.Player()
    if choice == 0:
        player.showSubtitles(False)
        return
    player.setSubtitleStream(streams[choice - 1]["index"])
    player.showSubtitles(True)


def choose_audio():
    transcoded = _transcoded()
    if transcoded:
        _choose_server_audio(transcoded)
        return
    found = _streams("audiostream")
    streams = found.get("audiostreams") or []
    if not streams:
        return
    current = (found.get("currentaudiostream") or {}).get("index")
    preselect = next((i for i, s in enumerate(streams) if s.get("index") == current), 0)
    labels = [_stream_label(s) for s in streams] + [items.text(32326)]
    choice = xbmcgui.Dialog().select(items.text(32324), labels, preselect=preselect)
    if choice == len(labels) - 1:
        # Kodi's own: delay, volume boost, passthrough.
        xbmc.executebuiltin("ActivateWindow(osdaudiosettings)")
    elif choice >= 0:
        xbmc.Player().setAudioStream(streams[choice]["index"])
