"""Actions the skin runs with RunScript(script.pneuma.helper,action=...,id=...).

    open      fill the detail page's properties and open it
    play      play through JellyCon, resuming when resume=true
    restart   play from the beginning
    played    toggle watched
    favorite  toggle favorite
    refresh   reload every row
    letter    filter a library grid to one letter, or clear it when that letter is picked again
"""
import time

import urllib.parse

import xbmc
import xbmcgui

from .items import art, meta_line, rating, text, PLAYABLE, TICKS_PER_SECOND
from .jellyfin import Jellyfin, REFRESH_PROPERTY
from .source import play_path

HOME = xbmcgui.Window(10000)
DETAILS_WINDOW = 1150
PREFIX = "Pneuma.Details."
FIELDS = ("Id", "Type", "Title", "Subtitle", "Plot", "Tagline", "Meta", "Genres",
          "Studio", "Fanart", "Logo", "Poster", "Landscape", "SeriesId", "SeasonId",
          "Progress", "Remaining", "PlayPath", "ResumePath", "PlayLabel", "Rating",
          "Played", "Favorite", "Code", "Director")


def refresh():
    HOME.setProperty(REFRESH_PROPERTY, str(int(time.time())))


def _set(values):
    for field in FIELDS:
        HOME.setProperty(PREFIX + field, str(values.get(field, "")))


def _play_target(api, item):
    """What the big Play button plays: the item itself, or a series' next episode."""
    if item.get("Type") in PLAYABLE:
        return item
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


def open_details(item_id):
    api = Jellyfin()
    item = api.item(item_id)
    if not item:
        return
    kind = item.get("Type")
    # Seasons open their series, so the page always has a backdrop and episode rows.
    if kind == "Season" and item.get("SeriesId"):
        return open_details(item["SeriesId"])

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
            left = int((target["RunTimeTicks"] - position) / TICKS_PER_SECOND / 60)
            remaining = text(32002) % left if left < 60 else text(32003) % divmod(left, 60)
            label = text(32001)
        if target is not item and target.get("Type") == "Episode":
            label = "{} {}".format(label, "S{}:E{}".format(
                target.get("ParentIndexNumber", "?"), target.get("IndexNumber", "?")))

    people = item.get("People") or []
    directors = [p["Name"] for p in people if p.get("Type") == "Director"]
    user = item.get("UserData") or {}
    _set({
        "Id": item["Id"],
        "Type": kind,
        "Title": item.get("Name", ""),
        "Subtitle": item.get("SeriesName", "") if kind == "Episode" else "",
        "Plot": item.get("Overview", ""),
        "Tagline": (item.get("Taglines") or [""])[0],
        "Meta": meta_line(item),
        "Rating": rating(item),
        "Genres": "  ·  ".join((item.get("Genres") or [])[:3]),
        "Studio": ((item.get("Studios") or [{}])[0]).get("Name", ""),
        "Director": ", ".join(directors[:2]),
        "Fanart": pictures.get("fanart", ""),
        "Logo": pictures.get("clearlogo", ""),
        "Poster": pictures.get("poster", ""),
        "Landscape": pictures.get("landscape", ""),
        "SeriesId": item.get("SeriesId") or (item["Id"] if kind == "Series" else ""),
        "SeasonId": item.get("SeasonId", ""),
        "Progress": progress,
        "Remaining": remaining,
        "PlayPath": play,
        "ResumePath": resume,
        "PlayLabel": label,
        "Played": "true" if user.get("Played") else "",
        "Favorite": "true" if user.get("IsFavorite") else "",
        "Code": "S{}:E{}".format(item.get("ParentIndexNumber"), item.get("IndexNumber"))
                if kind == "Episode" else "",
    })
    if xbmcgui.getCurrentWindowId() != 10000 + DETAILS_WINDOW:
        xbmc.executebuiltin("ActivateWindow({})".format(DETAILS_WINDOW))


def play(item_id, resume):
    api = Jellyfin()
    item = api.item(item_id)
    target = _play_target(api, item) if item else None
    if not target:
        return
    position = (target.get("UserData") or {}).get("PlaybackPositionTicks", 0) if resume else 0
    xbmc.executebuiltin("PlayMedia({})".format(play_path(target["Id"], position)))


def toggle(item_id, field):
    api = Jellyfin()
    item = api.item(item_id)
    if not item:
        return
    user = item.get("UserData") or {}
    if field == "played":
        path = "/UserPlayedItems/{}?userId={}".format(item_id, api.user)
        on = user.get("Played")
    else:
        path = "/UserFavoriteItems/{}?userId={}".format(item_id, api.user)
        on = user.get("IsFavorite")
    if on:
        api.delete(path)
    else:
        api.post(path)
    api.clear_cache()
    refresh()
    if HOME.getProperty(PREFIX + "Id") == item_id:
        open_details(item_id)


def library_path(n, letter=""):
    """The listing path for library tab n, sorted by the Sort setting and filtered to a letter."""
    path = "plugin://script.pneuma.helper/?row=library&id={}&type={}&sort={}".format(
        HOME.getProperty("Pneuma.Library.{}.Id".format(n)),
        HOME.getProperty("Pneuma.Library.{}.Type".format(n)),
        xbmc.getInfoLabel("Skin.String(pneuma.sort)"))
    return path + ("&letter=" + letter if letter else "")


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
        xbmc.executebuiltin("SetFocus({})".format(3000 + int(n)))


JELLYCON = "plugin://plugin.video.jellycon/"


def jellycon_path(view_id, kind):
    """The JellyCon listing for a library Pneuma has no tab for, built the way JellyCon builds its own."""
    if kind in ("boxsets", "playlists"):
        # The library's own children are its collections or playlists.
        query = {"ParentId": view_id, "ImageTypeLimit": 1, "format": "json"}
        url = "/Users/{userid}/Items?" + urllib.parse.urlencode(query)
        return JELLYCON + "?url=" + urllib.parse.quote(url) + "&mode=GET_CONTENT&media_type=" + kind
    return JELLYCON + "?mode=SHOW_ADDON_MENU&type=library_item&view_id=" + view_id


def open_library(view_id, kind):
    # A library with its own tab opens there. Any other opens in JellyCon.
    for n in range(1, 7):
        if HOME.getProperty("Pneuma.Library.{}.Id".format(n)) == view_id:
            xbmc.executebuiltin("SetFocus({})".format(9010 + n))
            xbmc.sleep(300)
            xbmc.executebuiltin("SetFocus({})".format(3000 + n))
            return
    xbmc.executebuiltin("ActivateWindow(Videos,{},return)".format(jellycon_path(view_id, kind)))


def run(params):
    action = params.get("action")
    item_id = params.get("id", "")
    if action == "open":
        open_details(item_id)
    elif action == "play":
        play(item_id, params.get("resume") == "true")
    elif action == "restart":
        play(item_id, False)
    elif action in ("played", "favorite"):
        toggle(item_id, action)
    elif action == "library":
        open_library(item_id, params.get("type", ""))
    elif action == "letter":
        letter(params.get("grid", "1"), params.get("letter", ""), params.get("init") == "true")
    elif action == "refresh":
        Jellyfin().clear_cache()
        refresh()
