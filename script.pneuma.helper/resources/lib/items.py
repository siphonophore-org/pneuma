"""Turns Jellyfin items into Kodi list items with the art and properties the skin reads.

Properties every item carries:
    pneuma.id, pneuma.type, pneuma.progress (0-100), pneuma.subtitle, pneuma.code, pneuma.runtime,
    pneuma.meta (one line: year, rating, runtime), the marks: played, unplayed, new, favorite,
    and what its buttons offer: playable, markable, shuffle, trailer
Art: poster, fanart, landscape, clearlogo, thumb.
"""
import os
import re
import urllib.parse

import xbmc
import xbmcaddon
import xbmcgui

# English for each string id, used when Kodi hasn't loaded the language file.
_ENGLISH = {}


def _english():
    """The helper's English strings, read from its strings.po for when Kodi has none loaded."""
    if not _ENGLISH:
        path = os.path.join(xbmcaddon.Addon("script.pneuma.helper").getAddonInfo("path"),
                            "resources", "language", "resource.language.en_gb", "strings.po")
        with open(path, encoding="utf-8") as po:
            for string_id, english in re.findall(r'msgctxt "#(\d+)"\nmsgid "((?:[^"\\]|\\.)*)"', po.read()):
                _ENGLISH[int(string_id)] = english.replace('\\"', '"')
    return _ENGLISH


_ADDON = None


def text(string_id):
    global _ADDON
    _ADDON = _ADDON or xbmcaddon.Addon("script.pneuma.helper")
    return _ADDON.getLocalizedString(string_id) or _english().get(string_id, "")

# Messages about the server not answering, which JellyCon's own setting can silence.
SERVER_TROUBLE = (32034, 32036, 32038)


def say(string_id):
    """Tells the viewer in a toast when something they asked for couldn't be done."""
    from .source import quiet_setting
    if string_id in SERVER_TROUBLE and quiet_setting():
        return
    xbmcgui.Dialog().notification("Pneuma", text(string_id), xbmcgui.NOTIFICATION_INFO, 4000, False)


# Images are fetched near the size they are drawn: smaller files decode faster.
POSTER_WIDTH = 360
LANDSCAPE_WIDTH = 480
BACKDROP_WIDTH = 1280

TICKS_PER_SECOND = 10000000
KODI_TYPES = {
    "Movie": "movie", "Series": "tvshow", "Season": "season", "Episode": "episode",
    "BoxSet": "set", "MusicVideo": "musicvideo", "Video": "video",
    "CollectionFolder": "", "UserView": "",
}
PLAYABLE = ("Movie", "Episode", "MusicVideo", "Video")
# Kinds with no page of their own: Select plays them.
DIRECT = ("Audio", "AudioBook", "TvChannel")
# Kinds JellyCon plays whole, one track after another.
PLAYS_ALL = ("MusicAlbum", "Playlist")
# Everything Play can start. A show plays its next episode, and a season its first unwatched one.
CAN_PLAY = PLAYABLE + DIRECT + PLAYS_ALL + ("Series", "Season")
# Kinds that hold other titles: Select opens their contents.
FOLDERS = ("BoxSet", "Playlist", "MusicAlbum", "Folder", "CollectionFolder")


def runtime(ticks):
    minutes = int((ticks or 0) / TICKS_PER_SECOND / 60)
    if minutes <= 0:
        return ""
    hours, minutes = divmod(minutes, 60)
    return text(32351) % (hours, minutes) if hours else text(32352) % minutes


def clip(words, limit):
    """Shortens text to about limit characters, so a box that can't add "…" itself never cuts a line
    mid-sentence. Ends at the last whole sentence when one fits, else at a word with "…"."""
    words = (words or "").strip()
    if len(words) <= limit:
        return words
    cut = words[:limit]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    if end > limit // 2:
        return cut[:end + 1]
    return cut.rsplit(" ", 1)[0].rstrip(",;:-") + "…"


# How much plot fits a three-line box at pneuma_plot: the detail page's is 960 wide, Home's hero 880.
PLOT_DETAILS, PLOT_HERO, PLOT_LINE = 190, 175, 64


def clock(ticks):
    """Where in a title something starts, such as 1:04:30."""
    seconds = int((ticks or 0) / TICKS_PER_SECOND)
    hours, rest = divmod(seconds, 3600)
    return "{}:{:02d}:{:02d}".format(hours, *divmod(rest, 60)) if hours else "{}:{:02d}".format(*divmod(rest, 60))


def media_size(source):
    """A version's size and bitrate, such as 42.1 GB · 58 Mbps."""
    parts = []
    size = source.get("Size") or 0
    if size:
        parts.append("{:.1f} GB".format(size / 1e9) if size >= 1e9 else "{:.0f} MB".format(size / 1e6))
    if source.get("Bitrate"):
        parts.append(text(32154) % "{:.1f}".format(source["Bitrate"] / 1e6))
    return "  ·  ".join(parts)


VIDEO_CODECS = {"hevc": "HEVC", "h264": "H.264", "av1": "AV1", "vp9": "VP9", "mpeg2video": "MPEG-2",
                "mpeg4": "MPEG-4", "vc1": "VC-1"}
VIDEO_RANGES = {"HDR10": "HDR10", "HDR10Plus": "HDR10+", "HLG": "HLG", "DOVI": "Dolby Vision",
                "DOVIWithHDR10": "Dolby Vision", "DOVIWithHLG": "Dolby Vision", "DOVIWithSDR": "Dolby Vision"}
AUDIO_CODECS = {"aac": "AAC", "ac3": "Dolby Digital", "eac3": "Dolby Digital Plus", "truehd": "Dolby TrueHD",
                "dts": "DTS", "flac": "FLAC", "opus": "Opus", "mp3": "MP3", "vorbis": "Vorbis"}
SUBTITLE_CODECS = {"subrip": "SRT", "srt": "SRT", "pgssub": "PGS", "hdmv_pgs_subtitle": "PGS", "ass": "ASS",
                   "ssa": "SSA", "dvdsub": "VobSub", "dvd_subtitle": "VobSub", "mov_text": "Text",
                   "webvtt": "WebVTT"}


def language_name(code):
    """The language's name, such as English for eng, or empty when the track has none."""
    code = (code or "").lower()
    if code in ("", "und"):
        return ""
    return xbmc.convertLanguage(code, xbmc.ENGLISH_NAME) or code.upper()


def video_lines(stream):
    width, height = stream.get("Width") or 0, stream.get("Height") or 0
    size = "4K" if width >= 3800 else "1080p" if width >= 1900 else "720p" if width >= 1260 else (
        "{}p".format(height) if height else "")
    codec = (stream.get("Codec") or "").lower()
    first = [size, VIDEO_CODECS.get(codec, codec.upper()), VIDEO_RANGES.get(stream.get("VideoRangeType") or "", "")]
    second = []
    if stream.get("RealFrameRate") or stream.get("AverageFrameRate"):
        second.append("{:g} fps".format(round(stream.get("RealFrameRate") or stream["AverageFrameRate"], 3)))
    if stream.get("BitRate"):
        second.append(text(32154) % "{:.1f}".format(stream["BitRate"] / 1e6))
    if stream.get("BitDepth"):
        second.append("{}-bit".format(stream["BitDepth"]))
    return ["  ·  ".join(p for p in first if p), "  ·  ".join(second)]


def audio_lines(stream):
    codec = (stream.get("Codec") or "").lower()
    layout = stream.get("ChannelLayout") or ""
    layout = {"stereo": text(32329), "mono": text(32327)}.get(layout, layout)
    first = [language_name(stream.get("Language")), AUDIO_CODECS.get(codec, codec.upper()), layout]
    second = []
    if stream.get("BitRate"):
        second.append("{:.0f} kbps".format(stream["BitRate"] / 1000))
    if stream.get("SampleRate"):
        second.append("{:g} kHz".format(stream["SampleRate"] / 1000))
    return ["  ·  ".join(p for p in first if p), "  ·  ".join(second)]


def subtitle_name(stream):
    codec = (stream.get("Codec") or "").lower()
    return " ".join(p for p in (language_name(stream.get("Language")) or text(32045),
                                SUBTITLE_CODECS.get(codec, codec.upper())) if p)


def episode_code(item):
    season, episode = item.get("ParentIndexNumber"), item.get("IndexNumber")
    if season == 0:
        return text(32019)
    if season is None or episode is None:
        return ""
    return "S{}:E{}".format(season, episode)


def meta_line(item):
    parts = []
    kind = item.get("Type")
    if kind == "Episode":
        code = episode_code(item)
        if code:
            parts.append(code)
    elif item.get("ProductionYear"):
        year = str(item["ProductionYear"])
        if kind == "Series" and item.get("Status") == "Continuing":
            year = text(32006) % year
        elif kind == "Series" and (item.get("EndDate") or "")[:4] not in ("", year):
            year += "–" + item["EndDate"][:4]
        parts.append(year)
    if item.get("OfficialRating"):
        parts.append(item["OfficialRating"])
    if kind in PLAYABLE and item.get("RunTimeTicks"):
        parts.append(runtime(item["RunTimeTicks"]))
    if kind == "Series" and item.get("ChildCount"):
        count = item["ChildCount"]
        parts.append(text(32004 if count == 1 else 32005) % count)
    return "  ·  ".join(parts)


# What a kind is called in a sentence, such as "Mark show as watched". Anything else is a title.
KIND_NAMES = {"Movie": 32022, "Series": 32023, "Season": 32024, "Episode": 32025, "Video": 32026, "MusicVideo": 32027,
              "MusicAlbum": 32032, "Playlist": 32033, "Person": 32048, "Audio": 32075, "BoxSet": 32079}


def played_label(kind, played):
    """The watched button's label, naming what it marks."""
    return text(32021 if played else 32020) % text(KIND_NAMES.get(kind, 32028))


def favorite_label(kind, favorite):
    """The favorite button's label, naming what it marks."""
    return text(32030 if favorite else 32029) % text(KIND_NAMES.get(kind, 32028))


def shuffle_label(kind):
    """The shuffle button's label, naming what it shuffles."""
    return text(32031) % text(KIND_NAMES.get(kind, 32028))


def rating(item):
    return "{:.1f}".format(item["CommunityRating"]) if item.get("CommunityRating") else ""


# Kinds that are watched one at a time, so an unwatched one gets a corner rather than a count.
WATCHABLE = ("Movie", "Episode", "Video", "MusicVideo")
# Kinds Jellyfin can't mark watched as a whole.
UNMARKABLE = ("Playlist", "TvChannel", "CollectionFolder", "UserView", "MusicAlbum", "Audio", "Person")
# JellyCon plays every episode or track under these in random order.
SHUFFLE_TYPES = ("Series", "Season", "Playlist", "MusicAlbum")


def youtube_trailers(item):
    """The title's trailers on YouTube, as (name, video id). Other sites can't be played."""
    trailers = []
    for trailer in item.get("RemoteTrailers") or []:
        try:
            address = urllib.parse.urlparse(trailer.get("Url") or "")
        except ValueError:  # not an address at all
            continue
        video = urllib.parse.parse_qs(address.query).get("v", [""])[0]
        if not video and address.netloc.endswith("youtu.be"):
            video = address.path.strip("/")
        # The id goes into a Kodi command, so only what YouTube's ids are made of gets through.
        if re.fullmatch(r"[A-Za-z0-9_-]{6,}", video):
            trailers.append((trailer.get("Name") or "", video))
    return trailers


def has_trailer(item):
    return bool(item.get("LocalTrailerCount") or youtube_trailers(item))


def fit(item, shape):
    """How a card shows its own picture. Kodi crops a picture's rounded-corner mask along with the
    picture, so one close to the card's shape is stretched to fit it exactly, and anything else
    is shown whole inside the card: "keep"."""
    ratio = item.get("PrimaryImageAspectRatio")
    if not ratio or not (item.get("ImageTags") or {}).get("Primary"):
        return ""
    return "" if abs(ratio / shape - 1) <= 0.12 else "keep"


def art(api, item):
    item_id = item["Id"]
    tags = item.get("ImageTags") or {}
    kind = item.get("Type")
    result = {}

    if tags.get("Primary"):
        primary = api.image(item_id, "Primary", tags["Primary"], POSTER_WIDTH)
        result["thumb" if kind == "Episode" else "poster"] = primary
    if kind in ("Episode", "Season") and item.get("SeriesPrimaryImageTag"):
        result["tvshow.poster"] = api.image(item["SeriesId"], "Primary", item["SeriesPrimaryImageTag"], POSTER_WIDTH)
        result.setdefault("poster", result["tvshow.poster"])

    backdrops = item.get("BackdropImageTags") or []
    backdrop = None
    if backdrops:
        backdrop = (item_id, backdrops[0])
    elif item.get("ParentBackdropItemId") and item.get("ParentBackdropImageTags"):
        backdrop = (item["ParentBackdropItemId"], item["ParentBackdropImageTags"][0])
    if backdrop:
        result["fanart"] = api.image(backdrop[0], "Backdrop", backdrop[1], BACKDROP_WIDTH, 0)

    if tags.get("Logo"):
        result["clearlogo"] = api.image(item_id, "Logo", tags["Logo"], 800)
    elif item.get("ParentLogoItemId") and item.get("ParentLogoImageTag"):
        result["clearlogo"] = api.image(item["ParentLogoItemId"], "Logo", item["ParentLogoImageTag"], 800)

    # Landscape cards: the item's thumb, an episode's still, else the backdrop.
    if tags.get("Thumb"):
        result["landscape"] = api.image(item_id, "Thumb", tags["Thumb"], LANDSCAPE_WIDTH)
    elif kind == "Episode" and tags.get("Primary"):
        result["landscape"] = api.image(item_id, "Primary", tags["Primary"], LANDSCAPE_WIDTH)
    elif item.get("ParentThumbItemId") and item.get("ParentThumbImageTag"):
        result["landscape"] = api.image(item["ParentThumbItemId"], "Thumb", item["ParentThumbImageTag"], LANDSCAPE_WIDTH)
    elif backdrop:
        result["landscape"] = api.image(backdrop[0], "Backdrop", backdrop[1], LANDSCAPE_WIDTH, 0)

    result.setdefault("thumb", result.get("poster") or result.get("landscape", ""))
    return result


def list_item(api, item):
    kind = item.get("Type", "")
    user = item.get("UserData") or {}
    title = item.get("Name", "")
    subtitle = ""
    if kind in ("Episode", "Season"):
        subtitle = item.get("SeriesName", "")
    # Music names who it's by. A track's own artists come before its album's.
    artists = (item.get("ArtistItems") or []) + (item.get("AlbumArtists") or [])
    if kind in ("Audio", "MusicAlbum", "MusicVideo") and artists:
        subtitle = ", ".join(a.get("Name", "") for a in (item.get("ArtistItems") or item.get("AlbumArtists"))[:3])
    li = xbmcgui.ListItem(title, offscreen=True)
    li.setLabel2(subtitle)
    li.setArt(art(api, item))

    tag = li.getVideoInfoTag()
    tag.setMediaType(KODI_TYPES.get(kind, "video"))
    tag.setTitle(title)
    tag.setPlot(item.get("Overview", ""))
    tag.setGenres(item.get("Genres") or [])
    if item.get("ProductionYear"):
        tag.setYear(item["ProductionYear"])
    if item.get("OfficialRating"):
        tag.setMpaa(item["OfficialRating"])
    if item.get("CommunityRating"):
        tag.setRating(float(item["CommunityRating"]))
    if item.get("RunTimeTicks"):
        tag.setDuration(int(item["RunTimeTicks"] / TICKS_PER_SECOND))
    if kind == "Episode":
        tag.setTvShowTitle(item.get("SeriesName", ""))
        if item.get("ParentIndexNumber") is not None:
            tag.setSeason(item["ParentIndexNumber"])
        if item.get("IndexNumber") is not None:
            tag.setEpisode(item["IndexNumber"])
    tag.setPlaycount(user.get("PlayCount", 0) if user.get("Played") else 0)
    position = user.get("PlaybackPositionTicks", 0)
    if position and item.get("RunTimeTicks"):
        tag.setResumePoint(position / TICKS_PER_SECOND, item["RunTimeTicks"] / TICKS_PER_SECOND)

    progress = 0
    if position and item.get("RunTimeTicks"):
        progress = int(position * 100 / item["RunTimeTicks"])
    li.setProperties({
        "pneuma.fit.poster": fit(item, 2 / 3),
        "pneuma.fit.square": fit(item, 1),
        "pneuma.id": item["Id"],
        "pneuma.type": kind,
        "pneuma.progress": str(progress) if progress else "",
        "pneuma.played": "true" if user.get("Played") else "",
        "pneuma.markable": "" if kind in UNMARKABLE else "true",
        "pneuma.shuffle": "true" if kind in SHUFFLE_TYPES else "",
        "pneuma.playable": "true" if kind in CAN_PLAY else "",
        "pneuma.new": "true" if kind in WATCHABLE and not user.get("Played") and not progress else "",
        "pneuma.trailer": "true" if has_trailer(item) else "",
        "pneuma.favorite": "true" if user.get("IsFavorite") else "",
        "pneuma.unplayed": str(user.get("UnplayedItemCount") or ""),
        "pneuma.subtitle": subtitle,
        "pneuma.code": episode_code(item),
        "pneuma.runtime": runtime(item.get("RunTimeTicks")),
        "pneuma.meta": meta_line(item),
        "pneuma.number": str(item["IndexNumber"]) if kind == "Audio" and item.get("IndexNumber") else "",
        "pneuma.artist": artists[0].get("Id", "") if artists and kind in ("Audio", "MusicAlbum") else "",
        "pneuma.artistname": artists[0].get("Name", "") if artists and kind in ("Audio", "MusicAlbum") else "",
        # Its place in the playlist it's listed from, which is what taking it out of the playlist names.
        "pneuma.entry": item.get("PlaylistItemId", ""),
    })
    return li
