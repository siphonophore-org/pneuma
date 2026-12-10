"""Plugin paths the skin uses for its rows and grids.

    ?row=continue                 Continue Watching
    ?row=nextup[&id=series]       Next Up
    ?row=libraries                the user's libraries, for the tab bar
    ?row=latest&id=library        Recently Added in one library
    ?row=library&id=library&sort= every item in one library
    ?row=seasons&id=series
    ?row=episodes&id=series&season=season
    ?row=cast&id=item
    ?row=similar&id=item
    ?row=library&id=view&type=movies&sort=name&letter=M&count=120
    ?row=search&q=text
    ?action=open&id=item          opens the detail page (items' own path)
"""
import sys
import urllib.parse

import xbmc
import xbmcgui
import xbmcplugin

from . import actions
from .items import list_item, text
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


# A large library loads a page at a time. The last card loads the next page.
PAGE = 120

# A library's grid shows only its own top-level kind, so a Movies library never lists shows.
LIBRARY_TYPES = {"movies": "Movie", "tvshows": "Series", "boxsets": "BoxSet", "musicvideos": "MusicVideo", "homevideos": "Video"}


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
    more_item = None

    if not api.ready:
        xbmcplugin.endOfDirectory(handle, succeeded=True, cacheToDisc=False)
        return

    if row == "libraries":
        for view in api.views():
            if view.get("CollectionType") not in ("movies", "tvshows", "boxsets", "homevideos", "musicvideos", None):
                continue
            li = xbmcgui.ListItem(view["Name"], offscreen=True)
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

    if row == "continue":
        items = api.resume()
    elif row == "nextup":
        items = api.next_up(series_id=item_id or None)
    elif row == "latest":
        items = api.latest(item_id) if item_id else []
    elif row == "library":
        sort, order = SORTS.get(params.get("sort", "name"), SORTS["name"])
        count = int(params.get("count") or PAGE)
        items, total = api.items(item_id, sort, order, limit=count, types=LIBRARY_TYPES.get(params.get("type", "")),
                                 letter=params.get("letter", ""))
        if total > len(items):
            more = dict(params, count=str(count + PAGE))
            more_item = xbmcgui.ListItem(text(32007), offscreen=True)
            more_item.setProperties({
                "pneuma.more": ADDON + "?" + urllib.parse.urlencode(more),
                "pneuma.type": "More",
                "pneuma.subtitle": text(32008) % (len(items), total),
            })
    elif row == "seasons":
        items = api.seasons(item_id)
    elif row == "episodes":
        items = api.episodes(item_id, params.get("season", ""))
    elif row == "similar":
        items = api.similar(item_id)
    elif row == "search":
        items = api.search(params.get("q", "")) if params.get("q") else []
    else:
        items = []

    for item in items:
        li = list_item(api, item)
        li.setProperty("IsPlayable", "false")
        # Pneuma's lists run their own onclick. The path serves other skins and views.
        entries.append((open_path(item["Id"]), li, False))

    if more_item:
        entries.append(("", more_item, False))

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
