"""Plugin paths the skin uses for its rows and grids.

    ?row=views                    every library, for the Libraries tab
    ?row=settings&section=home    one section of the Settings page
    ?row=home&key=movies          one of Home's rows, by its key in home_rows.py
    ?row=library&type=livetv      each Live TV channel, with what it's showing now
    ?row=library&id=library&sort= every item in one library
    ?row=seasons&id=series
    ?row=episodes&id=series&season=season
    ?row=cast&id=item
    ?row=similar&id=item
    ?row=library&id=view&type=movies&sort=name&letter=M
    ?row=search&q=text&type=movies|shows|episodes
    ?action=open&id=item          opens the item (items' own path)

A row that names no id, such as a page's rows before the page has a title, lists nothing.
"""
import sys
import urllib.parse

import xbmc
import xbmcgui
import xbmcplugin

from . import actions
from .items import LANDSCAPE_WIDTH, list_item
from .jellyfin import Jellyfin
from .source import log

ADDON = "plugin://script.pneuma.helper/"
SORTS = {
    "name": ("SortName", "Ascending"),
    "added": ("DateCreated", "Descending"),
    "released": ("PremiereDate", "Descending"),
    "rating": ("CommunityRating", "Descending"),
    "random": ("Random", "Ascending"),
}
CONTENT = {"Movie": "movies", "Series": "tvshows", "Episode": "episodes", "Season": "seasons"}


# Search has one row per kind.
SEARCH_KINDS = {"movies": "Movie", "shows": "Series", "episodes": "Episode"}

# A library's grid shows only its own top-level kind, so a Movies library never lists shows.
LIBRARY_TYPES = {
    "movies": "Movie", "tvshows": "Series", "musicvideos": "MusicVideo", "homevideos": "Video",
    "boxsets": "BoxSet", "playlists": "Playlist", "music": "MusicAlbum", "books": "Book,AudioBook",
    "folder": "children",
}


def open_path(item_id):
    return ADDON + "?action=open&id=" + item_id


def _settings(params):
    # Settings don't need the server, so they list even when signed out.
    from . import settings
    for setting in settings.rows(params.get("section", "")):
        li = xbmcgui.ListItem(setting["label"], setting["value"], offscreen=True)
        li.setProperties({"pneuma.key": setting["key"], "pneuma.kind": setting["kind"],
                          "pneuma.on": "true" if setting["on"] else "",
                          # Names this row as listed, so the skin can flip its switch at the press.
                          "pneuma.flip": "{}|{}".format(setting["key"], params.get("rev", ""))})
        yield "", li, False


def _views(api, params):
    # Every library, for the Libraries tab. Library images are wide, so they fill landscape cards.
    for view in api.views():
        li = xbmcgui.ListItem(view["Name"], offscreen=True)
        tag = (view.get("ImageTags") or {}).get("Primary")
        image = api.image(view["Id"], "Primary", tag, LANDSCAPE_WIDTH) if tag else ""
        li.setArt({"landscape": image, "thumb": image})
        li.setProperties({"pneuma.id": view["Id"], "pneuma.type": view.get("CollectionType") or ""})
        yield ADDON + "?row=library&id=" + view["Id"], li, True


# Rows about one title, which list nothing until the page names it.
NEED_ID = ("library", "seasons", "episodes", "similar")


def _cast(api, params):
    item = api.item(params.get("id", ""))
    # One card per person, with every role they play, in the server's order.
    people, roles = [], {}
    for person in item.get("People") or []:
        role = person.get("Role") or person.get("Type", "")
        if person["Id"] not in roles:
            people.append(person)
            roles[person["Id"]] = []
        if role and role not in roles[person["Id"]]:
            roles[person["Id"]].append(role)
    for person in people[:24]:
        role = ", ".join(roles[person["Id"]])
        li = xbmcgui.ListItem(person.get("Name", ""), role, offscreen=True)
        if person.get("PrimaryImageTag"):
            li.setArt({"thumb": api.image(person["Id"], "Primary", person["PrimaryImageTag"], 320)})
        li.setProperties({"pneuma.id": person["Id"], "pneuma.type": "Person", "pneuma.subtitle": role})
        yield "", li, False


def _channels(api, params):
    # The Live TV library: each channel with what's on now.
    for channel in api.channels_now():
        li = list_item(api, channel)
        li.setProperty("pneuma.subtitle", (channel.get("CurrentProgram") or {}).get("Name", ""))
        yield open_path(channel["Id"]), li, False


def _items(api, params):
    """The titles a row of cards lists."""
    row, item_id = params.get("row", ""), params.get("id", "")
    if row == "home":
        return api.home_row(params.get("key", ""))
    if row in NEED_ID and not item_id or row == "episodes" and not params.get("season"):
        return []
    if row == "library":
        sort, order = SORTS.get(params.get("sort", "name"), SORTS["name"])
        return api.items(item_id, sort, order, types=LIBRARY_TYPES.get(params.get("type", "")),
                         letter=params.get("letter", ""))
    if row == "seasons":
        return api.seasons(item_id)
    if row == "episodes":
        return api.episodes(item_id, params.get("season", ""))
    if row == "similar":
        return api.similar(item_id)
    if row == "search":
        kind = SEARCH_KINDS.get(params.get("type", ""))
        return api.search(params["q"], kind) if params.get("q") and kind else []
    return []


def _cards(api, params, handle):
    items = _items(api, params)
    kinds = {item.get("Type") for item in items}
    xbmcplugin.setContent(handle, CONTENT.get(kinds.pop(), "videos") if len(kinds) == 1 else "videos")
    for item in items:
        li = list_item(api, item)
        li.setProperty("IsPlayable", "false")
        # Pneuma's lists run their own onclick. The path serves other skins and views.
        yield open_path(item["Id"]), li, False


def run(argv):
    handle = int(argv[1])
    params = dict(urllib.parse.parse_qsl(argv[2].lstrip("?")))
    if params.get("action"):
        # Opening and playing are actions, not listings.
        xbmcplugin.endOfDirectory(handle, succeeded=False, updateListing=False, cacheToDisc=False)
        actions.run(params)
        return
    row = params.get("row", "")
    entries = []
    if row == "settings":
        entries = list(_settings(params))
    else:
        api = Jellyfin()
        if api.ready:
            if row == "views":
                entries = list(_views(api, params))
            elif row == "cast":
                entries = list(_cast(api, params))
            elif row == "library" and params.get("type") == "livetv":
                entries = list(_channels(api, params))
            else:
                entries = list(_cards(api, params, handle))
    xbmcplugin.addDirectoryItems(handle, entries)
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


def main():
    try:
        run(sys.argv)
    except Exception as error:  # never leave Kodi waiting on a broken listing
        log("row failed: {}".format(error), xbmc.LOGERROR)
        xbmcplugin.endOfDirectory(int(sys.argv[1]), succeeded=False)
