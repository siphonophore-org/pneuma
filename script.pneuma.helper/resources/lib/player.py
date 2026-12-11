"""What the player screens need that Kodi doesn't know: the title's logo, its media segments
for the seek bar and the skip button, and the next episode for Up next.

JellyCon plays the item and publishes it as now_playing. This reads that and fills
Window(Home) properties named Pneuma.Player.*.
"""
import io
import json
import os
import shutil

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from resources.lib import items
from resources.lib.items import TICKS_PER_SECOND
from resources.lib.ui import HOME, set_props
from resources.lib.jellyfin import Jellyfin
from resources.lib.source import NO_SUBTITLES, TRACKS, default_tracks, log, play_path, start

NOW_PLAYING = "plugin.video.jellycon-now_playing"
PREFIX = "Pneuma.Player."
PROPERTIES = ("Id", "Logo", "Title", "Subtitle", "Segments", "Skip", "Chapters",
              "Next.Image", "Next.Title", "Next.Subtitle")
# The skip button names the segment it skips.
SKIP_TEXT = {"Intro": 32300, "Recap": 32301, "Outro": 32302, "Preview": 32303, "Commercial": 32304}


def _set(name, value):
    set_props(PREFIX, {name: value})


def _subtitle(item):
    if item.get("Type") == "Episode":
        return "  ·  ".join(p for p in (items.episode_code(item), item.get("Name", "")) if p)
    return items.meta_line(item)


class Thumbnails:
    """A picture of where the scrub bar is, from the thumbnails Jellyfin makes for a title (its
    trickplay images). The server sends them as sheets of many small pictures, and Kodi can't show
    part of a picture, so the one wanted is cut out and saved. That needs Kodi's Pillow module:
    without it, or on a server that makes no thumbnails, the scrub bar simply has no picture."""
    WIDTH = 320

    def __init__(self):
        self.folder = os.path.join(xbmcvfs.translatePath("special://temp/"), "pneuma-scrub")
        self.clear()

    def clear(self):
        self.item_id, self.source, self.info, self.sheets, self.shown, self.wanted = None, "", None, {}, None, None
        HOME.clearProperty(PREFIX + "Thumb")

    def load(self, api, item_id, source_id):
        """Finds the title's thumbnails. Runs on the worker thread, as a title starts."""
        self.clear()
        try:
            from PIL import Image  # noqa: F401
        except ImportError:
            log("no Pillow module, so no scrub thumbnails", xbmc.LOGINFO)
            return
        every = api.trickplay(item_id)
        widths = every.get(source_id) or next(iter(every.values()), None)
        if not widths:
            log("no scrub thumbnails for this title", xbmc.LOGINFO)
            return
        width = min(widths, key=lambda w: abs(int(w) - self.WIDTH))
        self.item_id, self.source, self.info = item_id, source_id if source_id in every else "", dict(widths[width], Key=width)
        shutil.rmtree(self.folder, ignore_errors=True)
        os.makedirs(self.folder, exist_ok=True)

    def due(self, seconds):
        """Whether the picture for this moment is another one than the one showing. Runs every tick."""
        if not self.info or not self.info.get("Interval"):
            return False
        index = min(int(seconds * 1000 / self.info["Interval"]), max(self.info.get("ThumbnailCount", 1) - 1, 0))
        if index == self.shown:
            return False
        self.wanted = index
        return True

    def draw(self):
        """Cuts the wanted picture out of its sheet and shows it. Runs on the worker thread."""
        index, info = self.wanted, self.info
        if index is None or not info:
            return
        from PIL import Image
        across, down = info.get("TileWidth", 10), info.get("TileHeight", 10)
        sheet, place = divmod(index, across * down)
        if sheet not in self.sheets:
            query = {"mediaSourceId": self.source} if self.source else None
            data = Jellyfin().raw("/Videos/{}/Trickplay/{}/{}.jpg".format(self.item_id, info["Key"], sheet), query)
            if not data:
                self.shown = index
                return
            self.sheets = {sheet: Image.open(io.BytesIO(data))}  # one sheet at a time is plenty
        row, column = divmod(place, across)
        width, height = info.get("Width", self.WIDTH), info.get("Height", 180)
        path = os.path.join(self.folder, "{}.jpg".format(index))
        if not os.path.exists(path):
            box = (column * width, row * height, (column + 1) * width, (row + 1) * height)
            self.sheets[sheet].crop(box).convert("RGB").save(path, "JPEG", quality=85)
        self.shown = index
        _set("Thumb", path)


class NowPlaying:
    """The service's loop calls tick. A title's details come from the server, so tick only notes
    which title started, and the worker thread loads it."""

    def __init__(self):
        self.item_id = None
        self.wanted = None
        self.segments = []
        self.duration = 0
        self.player = xbmc.Player()
        self.thumbnails = Thumbnails()

    def clear(self):
        self.item_id, self.wanted, self.segments, self.duration = None, None, [], 0
        self.thumbnails.clear()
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
            # The server's chapters, for the player's previous and next buttons: a transcoded stream
            # carries none that Kodi can see.
            _set("Chapters", "true" if len(item.get("Chapters") or []) > 1 else "")
        self.thumbnails.load(api, item_id, play_data.get("source_id") or play_data.get("media_source_id") or item_id)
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

    def thumbnail_due(self):
        """Whether the scrub bar has focus and its picture is out of date. Runs every tick."""
        if not self.item_id or not HOME.getProperty(PREFIX + "Scrub"):
            return False
        try:
            return self.thumbnails.due(self.player.getTime())
        except RuntimeError:
            return False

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


_language = items.language_name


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


# How the server's codec names read in a track list, as on a title's page. Anything else shows in capitals.
CODECS = dict(items.AUDIO_CODECS, **items.SUBTITLE_CODECS)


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


def _rpc(method, **params):
    reply = json.loads(xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})))
    return reply.get("result"), reply.get("error")


def _playing_id():
    try:
        return json.loads(HOME.getProperty(NOW_PLAYING) or "{}").get("item_id", "")
    except ValueError:
        return ""


def chapter_target(starts, position, step):
    """Where the previous or next chapter button seeks to, in seconds, or None when there's nowhere
    to go. Previous goes to the start of this chapter, or of the one before when this one has only
    just begun."""
    if step > 0:
        return next((start for start in starts if start > position + 1), None)
    earlier = [start for start in starts if start < position - 3]
    return earlier[-1] if earlier else 0.0


def skip(step):
    """The player's previous and next buttons: a chapter when the title has chapters, else the
    title before or after it in the queue."""
    player = xbmc.Player()
    item = Jellyfin().item(_playing_id()) if _playing_id() else {}
    starts = [c.get("StartPositionTicks", 0) / TICKS_PER_SECOND for c in item.get("Chapters") or []]
    try:
        target = chapter_target(starts, player.getTime(), step) if len(starts) > 1 else None
    except RuntimeError:
        return
    if target is not None:
        player.seekTime(target)
    elif len(starts) <= 1 or step > 0:
        xbmc.executebuiltin("PlayerControl({})".format("Next" if step > 0 else "Previous"))


SPEEDS = [0.75, 1.0, 1.25, 1.5, 2.0]


def choose_speed():
    current = float(HOME.getProperty(PREFIX + "Tempo") or 1)
    labels = [items.text(32343) if speed == 1 else "{:g}x".format(speed) for speed in SPEEDS]
    choice = xbmcgui.Dialog().select(items.text(32342), labels, preselect=SPEEDS.index(current) if current in SPEEDS else 1)
    if choice < 0:
        return
    _, error = _rpc("Player.SetTempo", playerid=1, tempo=SPEEDS[choice])
    if error:
        # Kodi changes speed only for streams it plays in sync with the display.
        items.say(32344)
        return
    HOME.setProperty(PREFIX + "Tempo", str(SPEEDS[choice]))


def choose_quality():
    """Quality while playing: the server converts the title to fit a bitrate, or sends it as it is.
    The choice is JellyCon's own, and the title starts again from where it is."""
    from .settings import BITRATES
    from .source import jellycon_setting
    item_id = _playing_id()
    if not item_id:
        return
    forced = bool(_transcoded())
    current = int(jellycon_setting("force_max_stream_bitrate", "0") or 0)
    rates = [rate for rate in BITRATES if rate]
    labels = [items.text(32346)] + [items.text(32154) % rate for rate in rates]
    choice = xbmcgui.Dialog().select(items.text(32345), labels, preselect=min(current, len(rates) - 1) + 1 if forced else 0)
    if choice < 0:
        return
    try:
        position = int(xbmc.Player().getTime() * TICKS_PER_SECOND)
    except RuntimeError:
        position = 0
    path = play_path(item_id, position)
    if choice:
        xbmcaddon.Addon("plugin.video.jellycon").setSetting("force_max_stream_bitrate", str(choice - 1))
        path += "&force_transcode=true"
    start(path)


def show_queue():
    """What's queued, with the title playing marked. Picking another plays it."""
    found, _ = _rpc("Playlist.GetItems", playlistid=1, properties=["title", "showtitle"])
    entries = (found or {}).get("items") or []
    if len(entries) < 2:
        items.say(32348)
        return
    place, _ = _rpc("Player.GetProperties", playerid=1, properties=["position"])
    current = (place or {}).get("position", 0)
    labels = [" · ".join(p for p in (e.get("showtitle"), e.get("title") or e.get("label")) if p) for e in entries]
    choice = xbmcgui.Dialog().select(items.text(32347), labels, preselect=max(current, 0))
    if choice >= 0 and choice != current:
        _rpc("Player.GoTo", playerid=1, to=choice)


def menu():
    """The player's options button: speed, the queue, and Kodi's own picture settings."""
    # Quality (choose_quality) stays out of the menu until its restart is proven on more streams.
    choices = [(items.text(32342), choose_speed), (items.text(32347), show_queue), (items.text(32349), None)]
    choice = xbmcgui.Dialog().select(items.text(32341), [label for label, _ in choices])
    if choice < 0:
        return
    if choices[choice][1]:
        choices[choice][1]()
    else:
        xbmc.executebuiltin("ActivateWindow(osdvideosettings)")
