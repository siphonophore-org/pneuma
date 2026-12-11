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
    setting    change the Settings row with this key
    signin     open sign-in
    expired    the server turned the saved sign-in away
    refresh    reload what the server changed
"""
import random
import time
import urllib.parse

import xbmc
import xbmcgui

from .items import (art, clip, episode_code, runtime, favorite_label, has_trailer, meta_line, played_label, rating, say,
                    shuffle_label, text, youtube_trailers,
                    CAN_PLAY, DIRECT, FOLDERS, PLAYABLE, PLAYS_ALL, PLOT_DETAILS, PLOT_LINE,
                    SHUFFLE_TYPES, TICKS_PER_SECOND, UNMARKABLE)
from .jellyfin import Jellyfin, REFRESH_PROPERTY
from .source import LOADING, default_tracks, play_path, start
from .ui import HOME, focus, set_props, wait_for

DETAILS_WINDOW = 1150
PREFIX = "Pneuma.Details."
FIELDS = ("Id", "Type", "Title", "Subtitle", "Plot", "Tagline", "Meta", "Genres",
          "Fanart", "Logo", "SeriesId", "SeasonId", "Progress", "Remaining", "PlayPath",
          "ResumePath", "PlayLabel", "Rating", "Played", "Markable", "Favorite", "Director",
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
    play, resume, label, progress, remaining = "", "", text(32000), "", ""
    if target:
        user = target.get("UserData") or {}
        position = user.get("PlaybackPositionTicks", 0)
        play = play_path(target["Id"], 0)
        if position and target.get("RunTimeTicks"):
            resume = play_path(target["Id"], position)
            progress = str(int(position * 100 / target["RunTimeTicks"]))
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
        "Progress": progress,
        "Remaining": remaining,
        "PlayPath": play,
        "ResumePath": resume,
        "PlayLabel": label,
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
        if kind == "Series" and target is not None and target is not item:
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
    start(play_path(item_id, int(ticks or 0), tracks=default_tracks(item), version=_version(item_id)))


def _version(item_id):
    """The version picked on this title's page, when its page is the one showing."""
    return HOME.getProperty(PREFIX + "Version") if HOME.getProperty(PREFIX + "Id") == item_id else ""


def pick_version(item_id, version):
    """A version's card was pressed: Play starts that version, and the cards show its streams."""
    if version and HOME.getProperty(PREFIX + "Id") == item_id:
        HOME.setProperty(PREFIX + "Version", version)


def page_back():
    """Back on a page opened from another page returns to that page."""
    pages = [x for x in HOME.getProperty(PAGES).split("|") if x]
    if not pages:
        return
    before = pages[-1]
    # The buttons give way to the spinner at once, and the page before is forgotten only once it's back.
    HOME.setProperty(PREFIX + "Loading", "true")
    if open_details(before, came_back=True) is not False:
        HOME.setProperty(PAGES, "|".join(pages[:-1]))
    else:
        HOME.clearProperty(PREFIX + "Loading")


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
    tracks = default_tracks(dict(streams, MediaSources=[chosen]) if chosen else streams)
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

    start(path(entries[0], 0))
    # The rest join once the first is playing, as starting a title clears the queue.
    if len(entries) > 1 and wait_for("Player.HasMedia + !String.IsEmpty(Window(Home).Property(Pneuma.Player.Started))", 60):
        for entry in entries[1:QUEUE_LIMIT]:
            xbmc.executebuiltin("RunPlugin({}&action=add_to_playlist)".format(path(entry)), True)


def shuffle(item_id):
    api = Jellyfin()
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
    if kind not in UNMARKABLE:
        choices.append((played_label(kind, played), lambda: toggle(item_id, "played")))
    choices.append((favorite_label(kind, favorite), lambda: toggle(item_id, "favorite")))
    if xbmc.getInfoLabel("ListItem.Property(pneuma.trailer)") == "true":
        choices.append((text(32017), lambda: trailer(item_id)))
    if kind in SHUFFLE_TYPES:
        choices.append((shuffle_label(kind), lambda: shuffle(item_id)))
    # A queue only exists while something plays, which for Pneuma means music: leaving the video
    # player stops it.
    if kind in PLAYABLE + ("Audio",) and xbmc.getCondVisibility("Player.HasMedia"):
        choices.append((text(32067), lambda: queue(item_id)))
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
    pick = xbmcgui.Dialog().select(xbmc.getInfoLabel("ListItem.Label"), [label for label, _ in choices])
    if pick >= 0:
        choices[pick][1]()


# A library's own view options, kept in a skin string named for the library: how it sorts, and
# which of its titles show. An option left alone follows Settings, or shows everything.
VIEW_KEYS = ("sort", "show", "fav", "genre", "year", "by")
# The filters among them, which light the view button.
VIEW_FILTERS = ("show", "fav", "genre", "year")
# A music library lists its albums, or the artists who made them.
VIEW_BY = [("", 31975), ("artists", 31976)]
VIEW_SORTS = [("", 32051), ("name", 32131), ("added", 32132), ("released", 32133), ("rating", 32134),
              ("random", 32052)]
VIEW_SHOWS = [("", 32053), ("unwatched", 32054), ("watched", 32055)]


def view_options(library_id):
    saved = xbmc.getInfoLabel("Skin.String(pneuma.view.{})".format(library_id)).split("|")
    return dict(zip(VIEW_KEYS, saved + [""] * len(VIEW_KEYS)))


def _save_view(library_id, options):
    value = "|".join(options.get(key, "").replace("|", " ") for key in VIEW_KEYS)
    if value.strip("|"):
        xbmc.executebuiltin("Skin.SetString(pneuma.view.{},{})".format(library_id, value), True)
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
    """The view button over a library's letters: how the library sorts, which titles show, and a
    reset. The menu comes back after each choice, with the grid already changed behind it."""
    tab = HOME.getProperty("Pneuma.Tab")
    if not (tab.startswith("lib") and tab[3:].isdigit()):
        return
    n = tab[3:]
    library_id = HOME.getProperty("Pneuma.Library.{}.Id".format(n))
    pick = 0
    while True:
        options = view_options(library_id)
        rows = ["{}: {}".format(text(32056), text(dict(VIEW_SORTS).get(options["sort"], 32051))),
                "{}: {}".format(text(32063), _filter_summary(options) or text(32064))]
        music = HOME.getProperty("Pneuma.Library.{}.Type".format(n)) == "music"
        if music:
            rows.append("{}: {}".format(text(32076), xbmc.getLocalizedString(dict(VIEW_BY).get(options["by"], 31975))))
        # Reset puts the library back as it opens: the Settings sort, every title, no letter.
        changed = any(options[key] for key in VIEW_KEYS) or HOME.getProperty("Pneuma.Letter.{}".format(n))
        if changed:
            rows.append(text(32062))
        pick = xbmcgui.Dialog().select(text(32050), rows, preselect=pick)
        if pick < 0:
            break
        if pick == 0:
            chosen = _pick_from(text(32056), [text(label) for _, label in VIEW_SORTS],
                                [key for key, _ in VIEW_SORTS], options["sort"])
            if chosen is None:
                continue
            options["sort"] = chosen
            _apply_view(n, library_id, options)
        elif pick == 1:
            _choose_filter(n, library_id)
        elif music and pick == 2:
            options["by"] = "" if options["by"] else "artists"
            _apply_view(n, library_id, options)
        else:
            HOME.setProperty("Pneuma.Letter.{}".format(n), "")
            _apply_view(n, library_id, {})
            pick = 0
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
    _apply_view(n, HOME.getProperty("Pneuma.Library.{}.Id".format(n)), {})
    wait_for("Integer.IsGreater(Container({}).NumItems,0)".format(grid_control(n)), 5)
    xbmc.executebuiltin("SetFocus({})".format(grid_control(n)))


def _filter_summary(options):
    """The filters in use, such as Unwatched · Favorites · Comedy · 2020."""
    parts = [text(dict(VIEW_SHOWS)[options["show"]]) if options["show"] in dict(VIEW_SHOWS) and options["show"] else "",
             text(32065) if options["fav"] else "", options["genre"], options["year"]]
    return "  ·  ".join(p for p in parts if p)


def _apply_view(n, library_id, options):
    _save_view(library_id, options)
    # The grid lists again under the menu, at the letter it was on.
    letter(n, "", init=True)


def _choose_filter(n, library_id):
    """Which of a library's titles show: by watched state, favorites, one genre and one year."""
    api = Jellyfin()
    pick = 0
    while True:
        options = view_options(library_id)
        rows = ["{}: {}".format(text(32057), text(dict(VIEW_SHOWS).get(options["show"], 32053))),
                "{}: {}".format(text(32058), text(32180 if options["fav"] else 32145)),
                "{}: {}".format(text(32059), options["genre"] or text(32060)),
                "{}: {}".format(text(32061), options["year"] or text(32060))]
        pick = xbmcgui.Dialog().select(text(32063), rows, preselect=pick)
        if pick < 0:
            return
        if pick == 0:
            chosen = _pick_from(text(32057), [text(label) for _, label in VIEW_SHOWS],
                                [key for key, _ in VIEW_SHOWS], options["show"])
        elif pick == 1:
            chosen = "" if options["fav"] else "1"
        else:
            names = api.genres(library_id) if pick == 2 else api.years(library_id)
            chosen = _pick_from(text(32059 if pick == 2 else 32061), [text(32060)] + names, [""] + names,
                                options["genre" if pick == 2 else "year"])
        if chosen is None:
            continue
        options[("show", "fav", "genre", "year")[pick]] = chosen
        _apply_view(n, library_id, options)


def _pick_from(heading, labels, keys, current):
    """One of the keys, picked by its label, or None when the menu was backed out of."""
    chosen = xbmcgui.Dialog().select(heading, labels, preselect=keys.index(current) if current in keys else 0)
    return keys[chosen] if chosen >= 0 else None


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


def queue(item_id):
    """Adds a title to the end of what's playing, through JellyCon's own queue."""
    xbmc.executebuiltin("RunPlugin({}&action=add_to_playlist)".format(play_path(item_id)))
    say(32066)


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
    elif action == "view":
        # Each choice in these menus applies at once, so their button reads Dismiss.
        HOME.setProperty("Pneuma.Menu.Applies", "true")
        try:
            choose_view()
        finally:
            HOME.clearProperty("Pneuma.Menu.Applies")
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
