"""Plugin paths the skin uses for its rows and grids.

    ?row=continue                 Continue Watching
    ?row=nextup[&id=series]       Next Up
    ?row=libraries                the user's libraries, for the tab bar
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
    ?action=open&id=item          opens the detail page (items' own path)
"""
import sys
import urllib.parse

import xbmc
import xbmcgui
import xbmcplugin

from . import actions
from .items import LANDSCAPE_WIDTH, list_item
from .jellyfin import Jellyfin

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


def run(argv):
    handle = int(argv[1])
    params = dict(urllib.parse.parse_qsl(argv[2].lstrip("?")))

    if params.get("action"):
        # Opening and playing are actions, not listings.
        xbmcplugin.endOfDirectory(handle, succeeded=False, updateListing=False, cacheToDisc=False)
        actions.run(params)
        return

    api = Jellyfin()
    row = params.get("row", "")
    item_id = params.get("id", "")
    entries = []

    if row == "settings":
        # Settings don't need the server, so they list even when signed out.
        from . import settings
        for setting in settings.rows(params.get("section", "")):
            li = xbmcgui.ListItem(setting["label"], setting["value"], offscreen=True)
            li.setProperties({"pneuma.key": setting["key"], "pneuma.kind": setting["kind"],
                              "pneuma.on": "true" if setting["on"] else ""})
            entries.append(("", li, False))
        xbmcplugin.addDirectoryItems(handle, entries)
        xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
        return

    if not api.ready:
        xbmcplugin.endOfDirectory(handle, succeeded=True, cacheToDisc=False)
        return

    if row == "libraries":
        for view in api.views():
            if view.get("CollectionType") not in ("movies", "tvshows", "homevideos", "musicvideos", None):
                continue
            li = xbmcgui.ListItem(view["Name"], offscreen=True)
            li.setProperties({"pneuma.id": view["Id"], "pneuma.type": view.get("CollectionType") or ""})
            entries.append((ADDON + "?row=library&id=" + view["Id"], li, True))
        xbmcplugin.addDirectoryItems(handle, entries)
        xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
        return

    if row == "views":
        # Every library, for the Libraries tab. Library images are wide, so they fill landscape cards.
        for view in api.views():
            li = xbmcgui.ListItem(view["Name"], offscreen=True)
            tag = (view.get("ImageTags") or {}).get("Primary")
            image = api.image(view["Id"], "Primary", tag, LANDSCAPE_WIDTH) if tag else ""
            li.setArt({"landscape": image, "thumb": image})
            li.setProperties({"pneuma.id": view["Id"], "pneuma.type": view.get("CollectionType") or ""})
            entries.append((ADDON + "?row=library&id=" + view["Id"], li, True))
        xbmcplugin.addDirectoryItems(handle, entries)
        xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
        return

    if row == "cast":
        item = api.item(item_id)
        for person in (item.get("People") or [])[:24]:
            li = xbmcgui.ListItem(person.get("Name", ""), person.get("Role", ""), offscreen=True)
            if person.get("PrimaryImageTag"):
                li.setArt({"thumb": api.image(person["Id"], "Primary", person["PrimaryImageTag"], 320)})
            li.setProperties({"pneuma.id": person["Id"], "pneuma.type": "Person",
                              "pneuma.subtitle": person.get("Role") or person.get("Type", "")})
            entries.append(("", li, False))
        xbmcplugin.addDirectoryItems(handle, entries)
        xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
        return

    if row == "library" and params.get("type") == "livetv":
        for channel in api.channels_now():
            li = list_item(api, channel)
            now = (channel.get("CurrentProgram") or {}).get("Name", "")
            li.setProperty("pneuma.subtitle", now)
            entries.append((open_path(channel["Id"]), li, False))
        xbmcplugin.addDirectoryItems(handle, entries)
        xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
        return

    if row == "continue":
        items = api.resume()
    elif row == "nextup":
        items = api.next_up(series_id=item_id or None)
    elif row == "home":
        items = api.home_row(params.get("key", ""))
    elif row == "library":
        sort, order = SORTS.get(params.get("sort", "name"), SORTS["name"])
        items = api.items(item_id, sort, order, types=LIBRARY_TYPES.get(params.get("type", "")),
                           letter=params.get("letter", ""))
    elif row == "seasons":
        items = api.seasons(item_id)
    elif row == "episodes":
        items = api.episodes(item_id, params.get("season", ""))
    elif row == "similar":
        items = api.similar(item_id)
    elif row == "search":
        kind = SEARCH_KINDS.get(params.get("type", ""))
        items = api.search(params["q"], kind) if params.get("q") and kind else []
    else:
        items = []

    for item in items:
        li = list_item(api, item)
        li.setProperty("IsPlayable", "false")
        # Pneuma's lists run their own onclick. The path serves other skins and views.
        entries.append((open_path(item["Id"]), li, False))

    kinds = {item.get("Type") for item in items}
    if len(kinds) == 1:
        xbmcplugin.setContent(handle, CONTENT.get(kinds.pop(), "videos"))
    else:
        xbmcplugin.setContent(handle, "videos")
    xbmcplugin.addDirectoryItems(handle, entries)
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


def main():
    try:
        run(sys.argv)
    except Exception as error:  # never leave Kodi waiting on a broken listing
        xbmc.log("[Pneuma] row failed: {}".format(error), xbmc.LOGERROR)
        xbmcplugin.endOfDirectory(int(sys.argv[1]), succeeded=False)
