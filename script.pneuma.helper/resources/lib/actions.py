"""Actions the skin runs with RunScript(script.pneuma.helper,action=...,id=...).

    open       open a card: its page, its contents, or play it, by its kind (type=)
    pageback   Back on a page opened from another page
    play       play through JellyCon, resuming when resume=true
    restart    play from the beginning
    shuffle    play a show's episodes in random order
    trailer    play a title's trailer
    played     toggle watched
    favorite   toggle favorite
    menu       Pneuma's menu for the focused card
    library    open a library from the Libraries tab
    libback    Back inside an opened library or folder
    letter     filter a library grid to one letter, or clear it when that letter is picked again
    guide      open the Live TV guide
    subtitles  pick a subtitle track while playing
    audio      pick an audio track while playing
    playermenu the player's options: speed, quality, queue, sleep timer, playback info
    playerskip the player's previous and next buttons (step=): a chapter, or a title in the queue
    chapter    play a title from one of its chapters (ticks=)
    version    pick which of a title's versions Play starts (version=)
    picktrack  pick the audio or subtitle track Play starts with (kind=)
    view       a library's view options: sort, order and filters
    viewreset  put a library back as it opens
    setting    change the Settings row with this key
    signin     open sign-in
    expired    the server turned the saved sign-in away
    refresh    reload what the server changed
"""
import json
import random
import time
import urllib.parse

import xbmc
import xbmcgui

from .items import (art, clip, episode_code, favorite_label, has_trailer, meta_line, played_label, rating,
                    runtime, say, shuffle_label, text, youtube_trailers,
                    CAN_PLAY, DIRECT, FOLDERS, PLAYABLE, PLAYS_ALL, PLOT_DETAILS, PLOT_LINE, SHUFFLE_TYPES,
                    UNMARKABLE)
from .jellyfin import Jellyfin, REFRESH_PROPERTY
from .source import LOADING, default_tracks, log, play_path, start
from .ui import HOME, focus, set_props, set_skin_string, wait_for

DETAILS_WINDOW = 1150
PREFIX = "Pneuma.Details."
FIELDS = ("Id", "Type", "Title", "Subtitle", "Plot", "Tagline", "Meta", "Genres",
          "Fanart", "Logo", "SeriesId", "SeasonId", "PlayPath",
          "ResumePath", "PlayLabel", "Rating", "Audio", "Subtitles", "AudioLabel", "SubtitleLabel", "Played", "Markable", "Favorite", "Director",
          "Shuffle", "Trailer", "PlayedLabel", "FavoriteLabel", "ShuffleLabel", "Loading",
          "Collection", "CollectionId", "Version", "Media", "Portrait", "Critic")
YOUTUBE = "plugin.video.youtube"


def reload_grid(n):
    """Lists a grid again. It keeps showing what it has until the fresh listing arrives, so the
    screen never empties."""
    path = HOME.getProperty("Pneuma.Grid.{}".format(n))
    if path:
        HOME.setProperty("Pneuma.Grid.{}".format(n), path.split("&r=")[0] + "&r={}".format(time.time()))
    HOME.clearProperty("Pneuma.Grid.{}.Stale".format(n))


def mark_stale():
    """Something may have changed on the server that Home's rows don't show, such as a mark from
    another device. Grids out of sight list again when their tab opens. Nothing on screen reloads."""
    shown = HOME.getProperty("Pneuma.Tab")
    for n in range(1, OTHER + 1):
        if HOME.getProperty("Pneuma.Grid.{}".format(n)) and shown != "lib{}".format(n):
            HOME.setProperty("Pneuma.Grid.{}.Stale".format(n), "true")


def refresh():
    """Something changed on the server. The cache goes and the grid on screen lists again. Grids
    that aren't showing keep their titles and are marked stale, to list again when their tab opens.
    Pages reload their rows, and the service checks Home's rows, reloading only the ones that changed."""
    Jellyfin().clear_cache()
    shown = HOME.getProperty("Pneuma.Tab")
    for n in range(1, OTHER + 1):
        if not HOME.getProperty("Pneuma.Grid.{}".format(n)):
            continue
        if shown == "lib{}".format(n):
            reload_grid(n)
        else:
            HOME.setProperty("Pneuma.Grid.{}.Stale".format(n), "true")
    HOME.setProperty(REFRESH_PROPERTY, str(time.time()))


def _set(values):
    set_props(PREFIX, {field: values.get(field, "") for field in FIELDS})


def _play_target(api, item):
    """What the big Play button plays: the item itself, a series' next episode, or a season's first
    unwatched episode, falling back to its first."""
    if item.get("Type") in PLAYABLE:
        return item
    if item.get("Type") == "Season" and item.get("SeriesId"):
        episodes = api.episodes(item["SeriesId"], item["Id"])
        unwatched = [e for e in episodes if not (e.get("UserData") or {}).get("Played")]
        return (unwatched or episodes or [None])[0]
    if item.get("Type") == "Series":
        upcoming = api.next_up(limit=1, series_id=item["Id"])
        if upcoming:
            return upcoming[0]
        seasons = api.seasons(item["Id"])
        if seasons:
            episodes = api.episodes(item["Id"], seasons[0]["Id"])
            if episodes:
                return episodes[0]
    return None


# The pages opened one from another, such as a show, then a season, then an episode: the ids Back
# walks through before it leaves the detail page.
PAGES = "Pneuma.Details.Stack"


def _preview(item_id, kind, on_page):
    """What the focused card already shows of this title, so its page can open at once and fill in
    when the server answers. None when focus isn't on the title's card."""
    get = xbmc.getInfoLabel
    if get("ListItem.Property(pneuma.id)") != item_id:
        return None
    kind = kind or get("ListItem.Property(pneuma.type)")
    series, season = "", ""
    if kind == "Series":
        series = item_id
    elif on_page and kind in ("Episode", "Season"):
        # Opened from a show's or season's page, whose episodes row stays as it is.
        series = HOME.getProperty(PREFIX + "SeriesId")
        season = item_id if kind == "Season" else (
            get("Container({}).ListItem.Property(pneuma.id)".format(SEASONS_LIST))
            if HOME.getProperty(PREFIX + "Type") == "Series" else HOME.getProperty(PREFIX + "SeasonId"))
    return {
        "Id": item_id, "Type": kind, "Title": get("ListItem.Label"),
        "Subtitle": get("ListItem.Property(pneuma.subtitle)") if kind in ("Episode", "Season") else "",
        "Plot": clip(get("ListItem.Plot"), PLOT_DETAILS), "Meta": get("ListItem.Property(pneuma.meta)"),
        "Fanart": get("ListItem.Art(fanart)"), "Logo": get("ListItem.Art(clearlogo)"),
        "SeriesId": series, "SeasonId": season, "Loading": "true",
    }


def open_details(item_id, came_back=False, kind=""):
    """Opens a title's page. From a card, the page opens at once with what the card shows and its
    buttons follow when the server has answered."""
    api = Jellyfin()
    on_page = xbmcgui.getCurrentWindowId() == 10000 + DETAILS_WINDOW
    shown = HOME.getProperty(PREFIX + "Id")
    if not on_page:
        HOME.clearProperty(PAGES)
    elif shown and shown != item_id and not came_back:
        HOME.setProperty(PAGES, "|".join(x for x in (HOME.getProperty(PAGES), shown) if x))
    preview = _preview(item_id, kind, on_page) if not (on_page and shown == item_id) else None
    if preview:
        _set(preview)
        if not on_page:
            xbmc.executebuiltin("ActivateWindow({})".format(DETAILS_WINDOW))
    item = api.item(item_id)

    def still_wanted():
        """Whether the page this answer is for is still the one on screen. Back, or another card,
        may have come first while the server was thinking."""
        return not preview or (xbmcgui.getCurrentWindowId() == 10000 + DETAILS_WINDOW
                               and HOME.getProperty(PREFIX + "Id") == item_id)

    if not item:
        # The server didn't answer. A page that opened on its card's word alone closes again.
        say(32034)
        if still_wanted():
            HOME.clearProperty(PREFIX + "Loading")
            if preview and not on_page:
                xbmc.executebuiltin("Action(Back)")
        return False
    if not still_wanted():
        return False
    kind = item.get("Type")

    pictures = art(api, item)
    target = _play_target(api, item)
    play, resume, label, remaining = "", "", text(32000), ""
    if target:
        user = target.get("UserData") or {}
        position = user.get("PlaybackPositionTicks", 0)
        play = play_path(target["Id"], 0)
        if position and target.get("RunTimeTicks"):
            resume = play_path(target["Id"], position)
            # The button says how much is left, such as Resume · 18m.
            remaining = runtime(target["RunTimeTicks"] - position)
            label = text(32001)
        if target is not item and target.get("Type") == "Episode":
            label = " ".join(p for p in (label, episode_code(target)) if p)
        if remaining:
            label = "{}  ·  {}".format(label, remaining)

    people = item.get("People") or []
    directors = [p["Name"] for p in people if p.get("Type") == "Director"]
    user = item.get("UserData") or {}
    collection = api.collection_of(item) if kind == "Movie" else None
    sources = item.get("MediaSources") or []
    # A page opened again, such as after playback, keeps the version picked on it.
    version = HOME.getProperty(PREFIX + "Version") if shown == item_id else ""
    if version not in [s.get("Id") for s in sources]:
        version = ""
    meta = meta_line(item)
    critic = "{:.0f}%".format(item["CriticRating"]) if item.get("CriticRating") else ""
    portrait = ""
    if kind == "Person":
        meta = person_line(item)
        portrait = pictures.get("poster", "")
    if not still_wanted():
        return False
    # Kodi lists a row again only while the row shows, and rows with nothing to list are hidden. The
    # page holds its loading state a moment past the new title, which shows every row long enough
    # to ask for that title's own.
    loading = HOME.getProperty(PREFIX + "Loading")
    _set({
        "Loading": loading,
        "Collection": (collection or {}).get("Name", ""),
        "CollectionId": (collection or {}).get("Id", ""),
        "Version": version,
        "Media": "true" if sources and kind in PLAYABLE else "",
        "Portrait": portrait,
        "Critic": critic,
        "Id": item["Id"],
        "Type": kind,
        "Title": item.get("Name", ""),
        "Subtitle": item.get("SeriesName", "") if kind in ("Episode", "Season") else "",
        # A tagline takes the plot box's first line.
        "Plot": clip(item.get("Overview", ""), PLOT_DETAILS - (PLOT_LINE if item.get("Taglines") else 0)),
        "Tagline": (item.get("Taglines") or [""])[0],
        "Meta": meta,
        "Rating": rating(item),
        "Genres": "  ·  ".join((item.get("Genres") or [])[:3]),
        "Director": ", ".join(directors[:2]),
        "Fanart": pictures.get("fanart", ""),
        "Logo": pictures.get("clearlogo", ""),
        "SeriesId": item.get("SeriesId") or (item["Id"] if kind == "Series" else ""),
        "SeasonId": item["Id"] if kind == "Season" else item.get("SeasonId", ""),
        "PlayPath": play,
        "ResumePath": resume,
        "PlayLabel": label,
        **_track_props(item, target),
        "Played": "true" if user.get("Played") else "",
        "PlayedLabel": played_label(kind, user.get("Played")),
        "Markable": "" if kind in UNMARKABLE else "true",
        "Favorite": "true" if user.get("IsFavorite") else "",
        "FavoriteLabel": favorite_label(kind, user.get("IsFavorite")),
        "Shuffle": "true" if kind in SHUFFLE_TYPES else "",
        "ShuffleLabel": shuffle_label(kind),
        "Trailer": "true" if has_trailer(item) else "",
    })
    if loading:
        xbmc.sleep(250)
        HOME.clearProperty(PREFIX + "Loading")
    if on_page:
        if shown != item_id:
            # Another page in the same window: focus starts on its first button, as a fresh page's does.
            focus(100 if play else 103)
    else:
        if preview:
            # The page opened before its buttons were there. Focus goes to them unless it moved to the rows.
            if not xbmc.getCondVisibility("ControlGroup(200).HasFocus()"):
                focus(100 if play else 103)
        else:
            xbmc.executebuiltin("ActivateWindow({})".format(DETAILS_WINDOW))
    # A show's page opens on the season and episode Play starts, from a card or from another page.
    # A page that only read its title again keeps the place it has.
    if kind == "Series" and target is not None and target is not item and (not on_page or shown != item_id):
        if _select(SEASONS_LIST, target.get("SeasonId")):
            # The episodes row loads again for the season it moved to.
            wait_for("Container({}).IsUpdating".format(EPISODES_LIST), 0.5)
        _select(EPISODES_LIST, target.get("Id"))


SEASONS_LIST, EPISODES_LIST = 210, 211


def person_line(person):
    """When and where a person was born, and when they died."""
    born, died = (person.get("PremiereDate") or "")[:4], (person.get("EndDate") or "")[:4]
    years = text(32047) % (born, died) if born and died else text(32046) % born if born else ""
    return "  ·  ".join(p for p in [years] + (person.get("ProductionLocations") or [])[:1] if p)


def chapter(item_id, ticks):
    """Plays a title from one of its chapters."""
    if HOME.getProperty(LOADING):
        return
    HOME.setProperty(LOADING, str(time.time()))
    item = Jellyfin().item(item_id)
    if not item:
        HOME.clearProperty(LOADING)
        say(32034)
        return
    _, source = _page_streams(item)
    tracks = _picked(item_id) or default_tracks(dict(item, MediaSources=[source]) if source else item)
    start(play_path(item_id, int(ticks or 0), tracks=tracks, version=_version(item_id)))


# The audio and subtitle streams picked on a title's page, as "item:version:audio,subtitle", for Play
# to start with. Streams are numbered within a version, so a pick holds only for the version it was made on.
PICKED = PREFIX + "Tracks"


def _page_streams(item):
    """The streams of the version a title's page would play."""
    sources = item.get("MediaSources") or []
    version = _version(item.get("Id", ""))
    source = next((s for s in sources if s.get("Id") == version), sources[0] if sources else {})
    return source.get("MediaStreams") or item.get("MediaStreams") or [], source


def _picked(item_id):
    """The audio and subtitle streams picked for this title on its page, or None."""
    owner, version, pair = (HOME.getProperty(PICKED).split(":") + ["", ""])[:3]
    try:
        audio, subtitle = (int(n) for n in pair.split(","))
    except ValueError:
        return None
    return (audio, subtitle) if owner == item_id and version == _version(item_id) else None


def _track_props(item, target):
    """The audio and subtitle buttons on a page whose Play starts the title itself: each shows when
    there is a choice to make, and names the stream Play would use."""
    from . import player
    empty = {"Audio": "", "Subtitles": "", "AudioLabel": "", "SubtitleLabel": ""}
    if not target or target is not item:
        return empty
    streams, source = _page_streams(item)
    audios = [s for s in streams if s.get("Type") == "Audio"]
    subtitles = [s for s in streams if s.get("Type") == "Subtitle"]
    chosen = _picked(item["Id"]) or default_tracks(dict(item, MediaSources=[source]) if source else item)
    if not chosen:
        return empty
    audio = next((s for s in audios if s.get("Index") == chosen[0]), None)
    subtitle = next((s for s in subtitles if s.get("Index") == chosen[1]), None)
    return {
        "Audio": "true" if len(audios) > 1 else "",
        "Subtitles": "true" if subtitles else "",
        "AudioLabel": "{}: {}".format(text(32324), player._server_label(audio)) if audio else "",
        "SubtitleLabel": "{}: {}".format(text(32320), player._server_label(subtitle) if subtitle else text(32321)),
    }


def pick_track(item_id, kind):
    """The audio or subtitle button on a title's page: picks the stream Play starts with."""
    from . import player
    item = Jellyfin().item(item_id)
    if not item:
        say(32034)
        return
    streams, source = _page_streams(item)
    chosen = _picked(item_id) or default_tracks(dict(item, MediaSources=[source]) if source else item)
    if not chosen:
        return
    audio, subtitle = chosen
    if kind == "audio":
        tracks = [s for s in streams if s.get("Type") == "Audio"]
        current = next((n for n, s in enumerate(tracks) if s.get("Index") == audio), 0)
        pick = xbmcgui.Dialog().select(text(32324), [player._server_label(s) for s in tracks], preselect=current)
        if pick < 0:
            return
        audio = tracks[pick]["Index"]
    else:
        tracks = [s for s in streams if s.get("Type") == "Subtitle"]
        current = next((n + 1 for n, s in enumerate(tracks) if s.get("Index") == subtitle), 0)
        pick = xbmcgui.Dialog().select(text(32320), [text(32321)] + [player._server_label(s) for s in tracks],
                                       preselect=current)
        if pick < 0:
            return
        subtitle = tracks[pick - 1]["Index"] if pick else -1
    HOME.setProperty(PICKED, "{}:{}:{},{}".format(item_id, _version(item_id), audio, subtitle))
    set_props(PREFIX, _track_props(item, item))


def _version(item_id):
    """The version picked on this title's page, when its page is the one showing."""
    return HOME.getProperty(PREFIX + "Version") if HOME.getProperty(PREFIX + "Id") == item_id else ""


def pick_version(item_id, version):
    """A version's card was pressed: Play starts that version, and the cards show its streams."""
    if version and HOME.getProperty(PREFIX + "Id") == item_id:
        HOME.setProperty(PREFIX + "Version", version)
        # Streams are numbered within a version, so a pick made for another version goes.
        HOME.clearProperty(PICKED)
        item = Jellyfin().item(item_id)
        if item:
            set_props(PREFIX, _track_props(item, item))


def page_back():
    """Back on a page opened from another page returns to that page."""
    pages = [x for x in HOME.getProperty(PAGES).split("|") if x]
    if not pages:
        return
    before = pages[-1]
    # The buttons give way to the spinner at once.
    HOME.setProperty(PREFIX + "Loading", "true")
    if open_details(before, came_back=True) is False:
        HOME.clearProperty(PREFIX + "Loading")
    # A page the server gave no answer for is forgotten too, so Back never stays on a page for good.
    HOME.setProperty(PAGES, "|".join(pages[:-1]))


def _select(control, item_id, timeout=3.0):
    """Moves a list on the detail page to the item with this id once it loads, without taking focus,
    so a show opens on the season and episode Play starts. Returns whether the list moved."""
    if not item_id:
        return False
    loaded = "Integer.IsGreater(Container({0}).NumItems,0) + !Container({0}).IsUpdating".format(control)
    if not wait_for(loaded, timeout):
        return False
    for n in range(int(xbmc.getInfoLabel("Container({}).NumItems".format(control)) or 0)):
        if xbmc.getInfoLabel("Container({}).ListItemAbsolute({}).Property(pneuma.id)".format(control, n)) == item_id:
            current = int(xbmc.getInfoLabel("Container({}).CurrentItem".format(control)) or 1) - 1
            if n == current:
                return False
            xbmc.executebuiltin("Control.Move({},{})".format(control, n - current))
            return True
    return False


def play(item_id, resume, kind=""):
    """Plays a title, a show's next episode, or a season, album or playlist from its start."""
    api = Jellyfin()
    if HOME.getProperty(LOADING):
        # A title is already starting. The loading screen takes no keys, so a second press lands here.
        return
    # The loading screen answers the press, before the server is asked what to play.
    HOME.setProperty(LOADING, str(time.time()))
    item = {} if kind in DIRECT + PLAYS_ALL else api.item(item_id)
    kind = kind or item.get("Type", "")
    if kind == "Playlist":
        _play_playlist(api, item_id)
        return
    if kind in DIRECT + PLAYS_ALL:
        start(play_path(item_id))
        return
    target = _play_target(api, item) if item else None
    if not target:
        HOME.clearProperty(LOADING)
        say(32035 if item else 32034)
        return
    position = (target.get("UserData") or {}).get("PlaybackPositionTicks", 0) if resume else 0
    # A list's items carry no streams, so the episode a show or season plays is read once more.
    streams = target if target.get("MediaSources") or target.get("MediaStreams") else api.item(target["Id"])
    version = _version(target["Id"])
    chosen = next((s for s in streams.get("MediaSources") or [] if s.get("Id") == version), None)
    tracks = _picked(target["Id"]) or default_tracks(dict(streams, MediaSources=[chosen]) if chosen else streams)
    start(play_path(target["Id"], position, tracks=tracks, version=version if chosen else ""))


# How many of a playlist's entries are queued behind the first.
QUEUE_LIMIT = 100


def _play_playlist(api, playlist_id, shuffled=False):
    """Plays a playlist from its first entry, with the rest queued behind it in order. JellyCon
    queues only the episodes and tracks of a playlist, so one with movies in it would play nothing."""
    entries = api.playlist_items(playlist_id)
    if shuffled:
        random.shuffle(entries)
    if not entries:
        HOME.clearProperty(LOADING)
        say(32035)
        return

    def path(entry, resume_ticks=None):
        # Each entry names its own tracks, so JellyCon never stops to ask.
        return play_path(entry["Id"], resume_ticks, tracks=default_tracks(entry))

    # JellyCon stops whatever plays before it handles any request, so entries can't join a title
    # that's playing. They're all queued first, each through JellyCon so it reports their progress,
    # and then the queue starts.
    queue = xbmc.PlayList(xbmc.PLAYLIST_VIDEO)
    queue.clear()
    for count, entry in enumerate(entries[:QUEUE_LIMIT]):
        xbmc.executebuiltin("RunPlugin({}&action=add_to_playlist)".format(path(entry, 0)))
        waited = 0
        while queue.size() <= count and waited < 80:
            xbmc.sleep(100)
            waited += 1
        if queue.size() <= count:
            break
    if not queue.size():
        HOME.clearProperty(LOADING)
        say(32035)
        return
    xbmc.Player().play(queue)


# Pneuma's own queue: titles lined up from the title menu while nothing plays. It's Kodi's video
# playlist, which JellyCon fills, and this notes what it held when Pneuma last added to it, so
# whatever a later Play left there is never taken for the queue.
QUEUE = "Pneuma.Queue"
QUEUE_KINDS = PLAYABLE + ("Audio",)


def _queue_mark(queue):
    size = queue.size()
    return "{}|{}|{}".format(size, queue[0].getPath(), queue[size - 1].getPath()) if size else ""


def queued():
    """How many titles wait in Pneuma's queue."""
    queue = xbmc.PlayList(xbmc.PLAYLIST_VIDEO)
    mark = HOME.getProperty(QUEUE)
    return queue.size() if mark and mark == _queue_mark(queue) else 0


def enqueue(item_id, first=False):
    """Adds a title to the queue, at its end or as the next to play. JellyCon makes the entry, so
    it reports the title's progress as it does for any other."""
    queue = xbmc.PlayList(xbmc.PLAYLIST_VIDEO)
    if not queued():
        queue.clear()
    before = queue.size()
    item = Jellyfin().item(item_id)
    xbmc.executebuiltin("RunPlugin({}&action=add_to_playlist)".format(play_path(item_id, 0, tracks=default_tracks(item))))
    waited = 0
    while queue.size() <= before and waited < 80:
        xbmc.sleep(100)
        waited += 1
    if queue.size() <= before:
        say(32396)
        return
    if first:
        # The entry joins at the end, and changes places with each one before it until it leads.
        for position in range(before, 0, -1):
            xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "Playlist.Swap", "params": {
                "playlistid": xbmc.PLAYLIST_VIDEO, "position1": position, "position2": position - 1}}))
    HOME.setProperty(QUEUE, _queue_mark(queue))
    say(32365)


def play_queue():
    queue = xbmc.PlayList(xbmc.PLAYLIST_VIDEO)
    if not queued() or HOME.getProperty(LOADING):
        return
    HOME.setProperty(LOADING, str(time.time()))
    HOME.clearProperty(QUEUE)
    xbmc.Player().play(queue)


def play_on(item_id):
    """Plays a title on another device signed in to the server, such as a phone or another television."""
    api = Jellyfin()
    sessions = api.sessions()
    if not sessions:
        say(32369)
        return
    names = ["  ·  ".join(part for part in (s.get("DeviceName", ""), s.get("Client", "")) if part) for s in sessions]
    pick = xbmcgui.Dialog().select(text(32368), names)
    if pick < 0:
        return
    sent = api.post("/Sessions/{}/Playing?playCommand=PlayNow&itemIds={}".format(sessions[pick]["Id"], item_id))
    if sent:
        xbmcgui.Dialog().notification("Pneuma", text(32370) % sessions[pick].get("DeviceName", ""),
                                      xbmcgui.NOTIFICATION_INFO, 4000, False)
    else:
        say(32038)


def shuffle(item_id):
    api = Jellyfin()
    if HOME.getProperty(LOADING):
        return
    if api.item(item_id).get("Type") == "Playlist":
        HOME.setProperty(LOADING, str(time.time()))
        _play_playlist(api, item_id, shuffled=True)
        return
    start(play_path(item_id, shuffle=True))


def trailer(item_id):
    """Plays the trailer, or lets the viewer pick one when there are several. Local trailers play
    through JellyCon. YouTube trailers need the YouTube add-on, which Kodi offers to install."""
    api = Jellyfin()
    item = api.item(item_id)
    if not item:
        return
    choices = [(t.get("Name") or "", play_path(t["Id"], 0)) for t in api.local_trailers(item_id)]
    choices += [(name, "plugin://{}/play/?video_id={}".format(YOUTUBE, video))
                for name, video in youtube_trailers(item)]
    if not choices:
        say(32037)
        return
    pick = 0
    if len(choices) > 1:
        names = [name or "{} {}".format(text(32008), n + 1) for n, (name, _) in enumerate(choices)]
        pick = xbmcgui.Dialog().select(text(32008), names)
        if pick < 0:
            return
    path = choices[pick][1]
    if YOUTUBE in path and not xbmc.getCondVisibility("System.HasAddon({})".format(YOUTUBE)):
        xbmc.executebuiltin("InstallAddon({})".format(YOUTUBE))
        return
    start(path)


def toggle(item_id, field):
    """Marks a title watched or favorite, or takes the mark off. The button on screen flips at once,
    before the server is told, so the press is answered straight away."""
    api = Jellyfin()
    name = "Played" if field == "played" else "Favorite"
    # The page's properties outlive the page, so its window has to be the one on screen.
    on_page = HOME.getProperty(PREFIX + "Id") == item_id and xbmcgui.getCurrentWindowId() == 10000 + DETAILS_WINDOW
    on_hero = HOME.getProperty("Pneuma.Hero.Id") == item_id
    if on_page:
        on = bool(HOME.getProperty(PREFIX + name))
    elif on_hero:
        on = bool(HOME.getProperty("Pneuma.Hero." + name))
    else:
        user = api.item(item_id).get("UserData") or {}
        on = bool(user.get("Played" if field == "played" else "IsFavorite"))
    if on_page:
        kind = HOME.getProperty(PREFIX + "Type")
        HOME.setProperty(PREFIX + name, "" if on else "true")
        HOME.setProperty(PREFIX + name + "Label", (played_label if field == "played" else favorite_label)(kind, not on))
    if on_hero:
        HOME.setProperty("Pneuma.Hero." + name, "" if on else "true")
    path = "/{}/{}?userId={}".format("UserPlayedItems" if field == "played" else "UserFavoriteItems", item_id, api.user)
    if not (api.delete(path) if on else api.post(path)):
        # The server didn't take it, so the button goes back to what is true.
        if on_page:
            kind = HOME.getProperty(PREFIX + "Type")
            HOME.setProperty(PREFIX + name, "true" if on else "")
            HOME.setProperty(PREFIX + name + "Label", (played_label if field == "played" else favorite_label)(kind, on))
        if on_hero:
            HOME.setProperty("Pneuma.Hero." + name, "true" if on else "")
        say(32038)
        return
    refresh()
    if on_page:
        # The rest of the page follows: a show's Play moves to its next episode.
        open_details(item_id, came_back=True)


# Cards that aren't titles: the menu offers no watched or favorite mark for them.
NOT_TITLES = ("Chapter", "Version", "Genre", "Studio")


def menu():
    """Pneuma's menu for the focused title, opened by the context menu key: play, watched, favorite,
    trailer and shuffle, as the title allows."""
    # Kodi's menu opened first and draws nothing. Once it's gone, ListItem is the focused card again.
    xbmc.executebuiltin("Dialog.Close(contextmenu,true)")
    wait_for("!Window.IsVisible(contextmenu)", 1.0)
    item_id = xbmc.getInfoLabel("ListItem.Property(pneuma.id)")
    if not item_id:
        return
    kind = xbmc.getInfoLabel("ListItem.Property(pneuma.type)")
    played = xbmc.getInfoLabel("ListItem.Property(pneuma.played)") == "true"
    favorite = xbmc.getInfoLabel("ListItem.Property(pneuma.favorite)") == "true"
    resumes = bool(xbmc.getInfoLabel("ListItem.Property(pneuma.progress)"))
    choices = []
    if kind in CAN_PLAY:
        choices.append((text(32001) if resumes else text(32000), lambda: play(item_id, resumes, kind)))
    # A library's card carries the kind of library it is, in lower case, and a chapter's or a version's
    # card carries its title's id. None of them is a title to mark.
    title = kind[:1].isupper() and kind not in NOT_TITLES
    if title and kind not in UNMARKABLE:
        choices.append((played_label(kind, played), lambda: toggle(item_id, "played")))
    if title:
        choices.append((favorite_label(kind, favorite), lambda: toggle(item_id, "favorite")))
    if xbmc.getInfoLabel("ListItem.Property(pneuma.trailer)") == "true":
        choices.append((text(32017), lambda: trailer(item_id)))
    if kind in SHUFFLE_TYPES:
        choices.append((shuffle_label(kind), lambda: shuffle(item_id)))
    if kind in QUEUE_KINDS and not xbmc.Player().isPlaying():
        # JellyCon stops what plays before it adds to the queue, so the queue is built while nothing does.
        waiting = queued()
        if waiting:
            choices.append((text(32362), lambda: enqueue(item_id, first=True)))
        choices.append((text(32363), lambda: enqueue(item_id)))
        if waiting:
            choices.append((text(32364) % waiting, play_queue))
    if kind in CAN_PLAY:
        choices.append((text(32368), lambda: play_on(item_id)))
    if kind in PLAYABLE + ("Audio", "MusicAlbum", "Series", "Season"):
        choices.append((text(32069), lambda: add_to_playlist(item_id)))
    entry = xbmc.getInfoLabel("ListItem.Property(pneuma.entry)")
    listing = HOME.getProperty("Pneuma.Library.7.Id")
    if entry and HOME.getProperty("Pneuma.Tab") == "lib7" and HOME.getProperty("Pneuma.Library.7.Type") == "playlist":
        choices.append((text(32070), lambda: remove_from_playlist(listing, entry)))
    artist = xbmc.getInfoLabel("ListItem.Property(pneuma.artist)")
    artist_name = xbmc.getInfoLabel("ListItem.Property(pneuma.artistname)")
    if artist and HOME.getProperty("Pneuma.Library.7.Id") != artist:
        choices.append((text(32068) % artist_name, lambda: open_artist(artist, artist_name)))
    if not choices:
        return
    pick = xbmcgui.Dialog().select(xbmc.getInfoLabel("ListItem.Label"), [label for label, _ in choices])
    if pick >= 0:
        choices[pick][1]()


# A library's own view options, kept in a skin string named for the library: how it sorts, and
# which of its titles show. An option left alone follows Settings, or shows everything.
VIEW_KEYS = ("sort", "show", "fav", "genre", "year", "by", "order", "tag", "studio", "mpaa", "video")
# The filters among them, which light the view button.
VIEW_FILTERS = ("show", "fav", "genre", "year", "tag", "studio", "mpaa", "video")
# A music library lists its albums, or the artists who made them.
VIEW_BY = [("", 31975), ("artists", 31976)]
VIEW_SORTS = [("", 32051), ("name", 32131), ("added", 32132), ("released", 32133), ("rating", 32134),
              ("critics", 32355), ("runtime", 32353), ("plays", 32354), ("random", 32052)]
# Which way a sort runs. Left alone, each sort runs its usual way: names from A, dates from the newest.
VIEW_ORDERS = [("", 32051), ("asc", 32357), ("desc", 32358)]
# What a library's video is, for the kinds of library that hold single videos. These read the same in every language.
VIEW_VIDEOS = [("", 32060), ("4k", "4K"), ("hd", "HD"), ("sd", "SD")]
VIDEO_LIBRARIES = ("movies", "musicvideos", "homevideos")
VIEW_SHOWS = [("", 32053), ("unwatched", 32054), ("watched", 32055)]
VIEW_FAVORITES = [("", 32053), ("1", 32397), ("0", 32398)]


def view_options(library_id):
    saved = xbmc.getInfoLabel("Skin.String(pneuma.view.{})".format(library_id)).split("|")
    return dict(zip(VIEW_KEYS, saved + [""] * len(VIEW_KEYS)))


def _save_view(library_id, options):
    value = "|".join(options.get(key, "").replace("|", " ") for key in VIEW_KEYS)
    if value.strip("|"):
        set_skin_string("pneuma.view.{}".format(library_id), value)
    else:
        xbmc.executebuiltin("Skin.Reset(pneuma.view.{})".format(library_id), True)


def library_path(n, letter=""):
    """The listing path for library tab n: sorted and filtered by the library's own view options,
    then by the Sort setting, and filtered to a letter."""
    library_id = HOME.getProperty("Pneuma.Library.{}.Id".format(n))
    kind = HOME.getProperty("Pneuma.Library.{}.Type".format(n))
    options = view_options(library_id) if kind not in INSIDE else {}
    path = "plugin://script.pneuma.helper/?row=library&id={}&type={}&sort={}".format(
        library_id, kind, options.get("sort") or xbmc.getInfoLabel("Skin.String(pneuma.sort)"))
    if options.get("order"):
        path += "&order=" + options["order"]
    filtered = False
    for key in VIEW_FILTERS:
        if options.get(key):
            path += "&{}={}".format(key, urllib.parse.quote(options[key]))
            filtered = True
    if options.get("by") and kind == "music":
        path += "&by=" + options["by"]
        # Listing by artist is a view of its own: the button lights, and an empty list offers Reset.
        filtered = True
    # The view button lights while a library shows only some of its titles.
    HOME.setProperty("Pneuma.Library.{}.Filtered".format(n), "true" if filtered else "")
    return path + ("&letter=" + letter if letter else "")


def choose_view():
    """The view button over a library's letters opens the library's view options."""
    tab = HOME.getProperty("Pneuma.Tab")
    if not (tab.startswith("lib") and tab[3:].isdigit()):
        return
    n = tab[3:]
    from . import view
    view.show(n)
    # Focus goes back to the grid, or to Reset when the choices leave it empty.
    xbmc.executebuiltin("SetFocus({})".format(grid_control(n)))
    xbmc.executebuiltin("SetFocus(3098)")


def reset_view():
    """Reset, on a library that shows nothing: its own sort and filters go, and its letter."""
    tab = HOME.getProperty("Pneuma.Tab")
    if not (tab.startswith("lib") and tab[3:].isdigit()):
        return
    n = tab[3:]
    HOME.setProperty("Pneuma.Letter.{}".format(n), "")
    apply_view(n, HOME.getProperty("Pneuma.Library.{}.Id".format(n)), {})
    wait_for("Integer.IsGreater(Container({}).NumItems,0)".format(grid_control(n)), 5)
    xbmc.executebuiltin("SetFocus({})".format(grid_control(n)))


def video_label(key):
    label = dict(VIEW_VIDEOS).get(key, "")
    return text(label) if isinstance(label, int) else label


def apply_view(n, library_id, options):
    _save_view(library_id, options)
    # The grid lists again under the menu, at the letter it was on.
    letter(n, "", init=True)


def letter(n, chosen, init=False):
    # Picking the active letter again shows the whole library. init loads a tab's grid the first time.
    if init:
        chosen = HOME.getProperty("Pneuma.Letter.{}".format(n))
    elif HOME.getProperty("Pneuma.Letter.{}".format(n)) == chosen:
        chosen = ""
    HOME.setProperty("Pneuma.Letter.{}".format(n), chosen)
    HOME.setProperty("Pneuma.Letter.Current", chosen)
    HOME.setProperty("Pneuma.Grid.{}".format(n), library_path(n, chosen))
    if not init:
        xbmc.executebuiltin("SetFocus({})".format(grid_control(n)))


# Libraries open in grid 7, inside the Libraries tab. Collections, playlists and
# albums open in the same grid, and Back walks out one level at a time.
OTHER = 7
STACK = "Pneuma.Library.7.Stack"
# The tab a folder was opened from, and the control that had focus there, for Back.
CAME_FROM = "Pneuma.Library.7.From"
CAME_FROM_FOCUS = "Pneuma.Library.7.Focus"
LIBRARY_TABS = ["lib{}".format(n) for n in range(1, OTHER + 1)]


SQUARE_LIBRARIES = ("music", "playlists", "livetv")
SQUARE_FOLDERS = ("MusicAlbum", "Playlist")
ROW_FOLDERS = ("MusicAlbum", "Playlist")


def grid_control(n):
    return 3000 + int(n)


def _focused_name():
    """The focused card's name, as grid 7's heading. The stack keeps it, so it holds no separator."""
    return xbmc.getInfoLabel("ListItem.Label").replace("|", " ").replace(":", " ")


# What grid 7 lists besides a library: a folder's own children, a playlist's entries, or an
# artist's albums. None of them has a letter bar or view options.
INSIDE = ("folder", "playlist", "artist", "genre", "studio")
# An album or a playlist lists as rows, one title to a line, in its own order.
ROWS_PROPERTY = "Pneuma.Library.7.Rows"


def _show_other(item_id, kind, square, name="", rows=False):
    HOME.setProperty(ROWS_PROPERTY, "true" if rows else "")
    HOME.setProperty("Pneuma.Library.{}.Inside".format(OTHER), "true" if kind in INSIDE else "")
    HOME.setProperty("Pneuma.Library.{}.Name".format(OTHER), name)
    HOME.setProperty("Pneuma.Library.{}.Id".format(OTHER), item_id)
    HOME.setProperty("Pneuma.Library.{}.Type".format(OTHER), kind)
    HOME.setProperty("Pneuma.Library.{}.Square".format(OTHER), "true" if square else "")
    HOME.setProperty("Pneuma.Letter.{}".format(OTHER), "")
    HOME.setProperty("Pneuma.Letter.Current", "")
    HOME.setProperty("Pneuma.Grid.{}".format(OTHER), library_path(OTHER))
    _switch_grid("lib{}".format(OTHER), grid_control(OTHER))


def _switch_grid(tab, control):
    """Moves between library grids. Focus waits on a holder while one grid hides, or it would
    fall to the tab bar and leave for Home."""
    # Home's unseen holder keeps focus while one body hides and the next shows.
    xbmc.executebuiltin("SetFocus(9099)", True)
    n = tab[3:]
    if tab in LIBRARY_TABS and not HOME.getProperty("Pneuma.Grid." + n):
        letter(n, "", init=True)
    elif tab in LIBRARY_TABS and HOME.getProperty("Pneuma.Grid.{}.Stale".format(n)):
        reload_grid(n)
    HOME.setProperty("Pneuma.Tab", tab)
    focus(control)


def open_library(view_id, kind):
    """Every library opens in grid 7 inside the Libraries tab, so Back returns there.
    Live TV lists its channels, each with what it's showing now."""
    HOME.setProperty(CAME_FROM, "")
    HOME.setProperty(STACK, "")
    _show_other(view_id, kind, kind in SQUARE_LIBRARIES, _focused_name())


def open_item(item_id, kind=""):
    """Opens a card by its kind: folders open in grid 7, music and channels play, a book says where
    it reads, and anything else gets its page. The skin passes the kind; without it the server is asked."""
    if not item_id:
        return
    if not kind:
        kind = Jellyfin().item(item_id).get("Type", "")
    tab = HOME.getProperty("Pneuma.Tab")
    on_page = xbmcgui.getCurrentWindowId() == 10000 + DETAILS_WINDOW
    if kind in ("Genre", "Studio"):
        open_tag(item_id, kind, xbmc.getInfoLabel("ListItem.Label"))
    elif kind in FOLDERS and kind != "BoxSet" and not on_page:
        if tab == "lib{}".format(OTHER):
            # Where Back returns to: the grid as it is, and the card that was opened.
            here = ":".join([HOME.getProperty("Pneuma.Library.7." + key) for key in ("Id", "Type", "Square")]
                            + ["true" if HOME.getProperty(ROWS_PROPERTY) else ""]
                            + [xbmc.getInfoLabel("Container(3007).CurrentItem") or "1",
                               HOME.getProperty("Pneuma.Library.7.Name")])
            HOME.setProperty(STACK, "|".join(x for x in (HOME.getProperty(STACK), here) if x))
        else:
            # A folder opened from a tab's own cards opens in grid 7, and Back returns to that card.
            HOME.setProperty(STACK, "")
            HOME.setProperty(CAME_FROM, tab)
            HOME.setProperty(CAME_FROM_FOCUS, xbmc.getInfoLabel("System.CurrentControlId"))
        _show_other(item_id, "playlist" if kind == "Playlist" else "folder", kind in SQUARE_FOLDERS,
                    _focused_name(), rows=kind in ROW_FOLDERS)
    elif kind == "MusicArtist":
        open_artist(item_id, xbmc.getInfoLabel("ListItem.Label"))
    elif kind in DIRECT:
        start(play_path(item_id))
    elif kind == "Book":
        xbmcgui.Dialog().notification(xbmc.getInfoLabel("ListItem.Label"), text(32007), time=3000)
    elif kind == "BoxSet" or kind not in FOLDERS:
        # A collection has a page of its own: what it's about, then its movies.
        open_details(item_id, kind=kind)


def open_artist(artist_id, name):
    """An artist's albums, in grid 7 under the artist's name. Back returns to where it was opened from."""
    if not artist_id:
        return
    tab = HOME.getProperty("Pneuma.Tab")
    if tab == "lib{}".format(OTHER):
        here = ":".join([HOME.getProperty("Pneuma.Library.7." + key) for key in ("Id", "Type", "Square")]
                        + ["true" if HOME.getProperty(ROWS_PROPERTY) else ""]
                        + [xbmc.getInfoLabel("Container(3007).CurrentItem") or "1",
                           HOME.getProperty("Pneuma.Library.7.Name")])
        HOME.setProperty(STACK, "|".join(x for x in (HOME.getProperty(STACK), here) if x))
    else:
        HOME.setProperty(STACK, "")
        HOME.setProperty(CAME_FROM, tab)
        HOME.setProperty(CAME_FROM_FOCUS, xbmc.getInfoLabel("System.CurrentControlId"))
    _show_other(artist_id, "artist", True, name.replace("|", " ").replace(":", " "))


def add_to_playlist(item_id):
    """Adds a title to one of the user's playlists, or to one made here and now."""
    api = Jellyfin()
    lists = api.playlists()
    pick = xbmcgui.Dialog().select(text(32069), [text(32071)] + [p.get("Name", "") for p in lists])
    if pick < 0:
        return
    ids = urllib.parse.quote(item_id)
    if pick == 0:
        name = xbmcgui.Dialog().input(text(32072)).strip()
        if not name:
            return
        done = api.post("/Playlists?name={}&ids={}&userId={}".format(urllib.parse.quote(name), ids, api.user))
    else:
        name = lists[pick - 1].get("Name", "")
        done = api.post("/Playlists/{}/Items?ids={}&userId={}".format(lists[pick - 1]["Id"], ids, api.user))
    if done:
        xbmcgui.Dialog().notification(text(32069), text(32073) % name, time=3000)
        mark_stale()
    else:
        say(32038)


def remove_from_playlist(playlist_id, entry):
    """Takes one entry out of the playlist that grid 7 is listing, and lists it again."""
    if not (playlist_id and entry):
        return
    if Jellyfin().delete("/Playlists/{}/Items?entryIds={}".format(playlist_id, urllib.parse.quote(entry))):
        say(32074)
        reload_grid(OTHER)
    else:
        say(32038)


def open_tag(tag_id, kind, name):
    """Every movie and show of one genre or from one studio, in grid 7 under its name. A page's
    genre or studio opens it, and the page gives way to it."""
    tab = HOME.getProperty("Pneuma.Tab")
    if tab != "lib{}".format(OTHER):
        HOME.setProperty(CAME_FROM, tab)
        HOME.setProperty(CAME_FROM_FOCUS, "")
    HOME.setProperty(STACK, "")
    if xbmcgui.getCurrentWindowId() == 10000 + DETAILS_WINDOW:
        HOME.clearProperty(PAGES)
        # Home comes back in place of the page, and the grid takes focus once it's there.
        xbmc.executebuiltin("ActivateWindow(home)")
        wait_for("Window.IsActive(home)", 2)
        xbmc.sleep(200)
    _show_other(tag_id, kind.lower(), False, name.replace("|", " ").replace(":", " "))


def library_back():
    """Back in grid 7: up one folder, or out to the tab it was opened from."""
    stack = [x for x in HOME.getProperty(STACK).split("|") if x]
    if stack:
        item_id, kind, square, rows, position, name = (stack.pop().split(":", 5) + ["", "", ""])[:6]
        HOME.setProperty(STACK, "|".join(stack))
        _show_other(item_id, kind, square, name, rows=bool(rows))
        # The grid lists again, and focus goes back to the card the folder was opened from.
        if position.isdigit() and int(position) > 1:
            wait_for("Container(3007).IsUpdating", 0.3)
            wait_for("!Container(3007).IsUpdating", 3)
            xbmc.executebuiltin("SetFocus(3007,{},absolute)".format(int(position) - 1))
        return
    came_from = HOME.getProperty(CAME_FROM)
    if came_from in LIBRARY_TABS:
        _switch_grid(came_from, grid_control(came_from[3:]))
        return
    if came_from:
        HOME.setProperty("Pneuma.Tab", came_from)
        focus(HOME.getProperty(CAME_FROM_FOCUS) or 9001)
        return
    HOME.setProperty("Pneuma.Tab", "libraries")
    focus(7001)


def run(params):
    try:
        _run(params)
    except Exception as error:  # an action that fails says so in the log, never in Kodi's error dialog
        log("{} failed: {}".format(params.get("action"), error), xbmc.LOGERROR)
        HOME.clearProperty(LOADING)
    finally:
        # The card that was pressed stops showing its spinner.
        HOME.clearProperty("Pneuma.Opening")
        HOME.clearProperty("Pneuma.Player.Pending")


def _run(params):
    action = params.get("action")
    item_id = params.get("id", "")
    if action == "open":
        open_item(item_id, params.get("type", ""))
    elif action == "play":
        play(item_id, params.get("resume") == "true")
    elif action == "restart":
        play(item_id, False)
    elif action == "guide":
        from . import guide
        guide.show()
    elif action == "shuffle":
        shuffle(item_id)
    elif action == "trailer":
        trailer(item_id)
    elif action == "menu":
        menu()
    elif action in ("played", "favorite"):
        toggle(item_id, action)
    elif action == "library":
        open_library(item_id, params.get("type", ""))
    elif action == "setting":
        from . import settings
        settings.change(params.get("key", ""))
    elif action == "signin":
        from . import signin
        signin.start(change_server=params.get("server") == "true")
    elif action == "expired":
        from . import signin
        signin.expired()
    elif action == "subtitles":
        from . import player
        player.choose_subtitles()
    elif action == "audio":
        from . import player
        player.choose_audio()
    elif action == "playermenu":
        from . import player
        player.menu()
    elif action == "playerskip":
        from . import player
        player.skip(int(params.get("step", "1")))
    elif action == "chapter":
        chapter(item_id, params.get("ticks", "0"))
    elif action == "version":
        pick_version(item_id, params.get("version", ""))
    elif action == "picktrack":
        pick_track(item_id, params.get("kind", "audio"))
    elif action == "view":
        choose_view()
    elif action == "viewreset":
        reset_view()
    elif action == "pageback":
        page_back()
    elif action == "libback":
        library_back()
    elif action == "letter":
        letter(params.get("grid", "1"), params.get("letter", ""), params.get("init") == "true")
    elif action == "refresh":
        refresh()
