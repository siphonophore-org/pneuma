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
    ?row=chapters&id=item         a title's chapters, each with its picture and where it starts
    ?row=extras&id=item           a title's special features
    ?row=collection&id=boxset     the titles in the collection a movie belongs to
    ?row=person&id=person&type=Movie|Series   what a person is in
    ?row=media&id=item&version=   a title's versions and streams, as cards of text
    ?row=library&id=view&type=movies&sort=name&letter=M
    ?row=search&q=text&type=movies|shows|episodes|collections|people|albums|artists|tracks|channels
    ?row=suggestions              titles to try, for the Search tab before a search and after an empty one
    ?action=open&id=item          opens the item (items' own path)

A row that names no id, such as a page's rows before the page has a title, lists nothing.
"""
import sys
import urllib.parse

import xbmc
import xbmcgui
import xbmcplugin

from . import actions
from .items import (LANDSCAPE_WIDTH, audio_lines, clock, list_item, media_size, subtitle_name, text,
                    video_lines)
from .jellyfin import Jellyfin
from .source import log

ADDON = "plugin://script.pneuma.helper/"
SORTS = {
    "name": ("SortName", "Ascending"),
    "added": ("DateCreated", "Descending"),
    "released": ("PremiereDate", "Descending"),
    "rating": ("CommunityRating", "Descending"),
    "critics": ("CriticRating", "Descending"),
    "runtime": ("Runtime", "Ascending"),
    "plays": ("PlayCount", "Descending"),
    "random": ("Random", "Ascending"),
}
CONTENT = {"Movie": "movies", "Series": "tvshows", "Episode": "episodes", "Season": "seasons"}


# Search has one row per kind.
SEARCH_KINDS = {"movies": "Movie", "shows": "Series", "episodes": "Episode", "collections": "BoxSet",
                "albums": "MusicAlbum", "tracks": "Audio", "channels": "TvChannel", "people": "Person",
                "artists": "MusicArtist"}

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
NEED_ID = ("library", "seasons", "episodes", "similar", "extras", "collection", "person")


# What a person did, for a card with no role of its own. The server names these in English, run together.
PERSON_KINDS = {"GuestStar": 32080, "Director": 32078, "Actor": 32081, "Writer": 32082, "Producer": 32083}


def _cast(api, params):
    item = api.item(params.get("id", ""))
    # One card per person, with every role they play, in the server's order.
    people, roles = [], {}
    # An episode's guest stars get a row of their own, apart from the show's cast.
    guests = params.get("part") == "guests"
    for person in item.get("People") or []:
        if (person.get("Type") == "GuestStar") != guests:
            continue
        role = person.get("Role") or PERSON_KINDS.get(person.get("Type", ""), person.get("Type", ""))
        role = text(role) if isinstance(role, int) else role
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


def _tags(api, params):
    """A title's genres, studios and directors, each of which opens what else it has."""
    item = api.item(params.get("id", ""))
    found = [(g, "Genre", 32059) for g in item.get("GenreItems") or []]
    found += [(s, "Studio", 32077) for s in item.get("Studios") or []]
    found += [(p, "Person", 32078) for p in item.get("People") or [] if p.get("Type") == "Director"]
    for tag, kind, label in found[:20]:
        if not tag.get("Id"):
            continue
        li = xbmcgui.ListItem(tag.get("Name", ""), text(label), offscreen=True)
        li.setProperties({"pneuma.id": tag["Id"], "pneuma.type": kind, "pneuma.subtitle": text(label)})
        yield "", li, False


def _chapters(api, params):
    """A title's chapters. One chapter, or chapters with no names and no pictures, say nothing a
    progress bar doesn't, so they list nothing."""
    item = api.item(params.get("id", ""))
    chapters = item.get("Chapters") or []
    if len(chapters) < 2 or not any(c.get("ImageTag") for c in chapters):
        return
    for index, chapter in enumerate(chapters):
        ticks = chapter.get("StartPositionTicks", 0)
        li = xbmcgui.ListItem(chapter.get("Name") or text(32041) % (index + 1), offscreen=True)
        image = ""
        if chapter.get("ImageTag"):
            image = api.image(item["Id"], "Chapter", chapter["ImageTag"], LANDSCAPE_WIDTH, index)
        li.setArt({"landscape": image, "thumb": image})
        li.setProperties({"pneuma.id": item["Id"], "pneuma.type": "Chapter", "pneuma.ticks": str(ticks),
                          "pneuma.subtitle": clock(ticks), "pneuma.meta": clock(ticks)})
        yield "", li, False


def _media(api, params):
    """A title's versions and streams as cards of text. A version's card picks that version."""
    item = api.item(params.get("id", ""))
    sources = item.get("MediaSources") or []
    if not sources:
        return
    chosen = next((s for s in sources if s.get("Id") == params.get("version")), sources[0])

    def card(heading, lines, **properties):
        li = xbmcgui.ListItem(heading, offscreen=True)
        li.setProperties(dict({"pneuma.detail": "[CR]".join(line for line in lines if line)}, **properties))
        return "", li, False

    if len(sources) > 1:
        for source in sources:
            yield card(text(32042), [source.get("Name", ""), media_size(source)],
                       **{"pneuma.id": item["Id"], "pneuma.type": "Version", "pneuma.version": source.get("Id", ""),
                          "pneuma.on": "true" if source is chosen else ""})
    streams = chosen.get("MediaStreams") or []
    for stream in streams:
        if stream.get("Type") == "Video":
            yield card(text(32043), video_lines(stream))
    for stream in streams:
        if stream.get("Type") == "Audio":
            yield card(text(32324), audio_lines(stream))
    subtitles = [s for s in streams if s.get("Type") == "Subtitle"]
    if subtitles:
        names = []
        for stream in subtitles:
            name = subtitle_name(stream)
            if name not in names:
                names.append(name)
        yield card(text(32320), [", ".join(names[:12]) + ("…" if len(names) > 12 else "")])
    yield card(text(32044), [(chosen.get("Container") or "").upper(), media_size(chosen)])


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
    if row == "library" and params.get("type") == "artist":
        return api.artist_albums(item_id)
    if row == "library" and params.get("type") == "playlist":
        return api.playlist_items(item_id)
    if row == "library" and params.get("type") in ("genre", "studio"):
        return api.tagged(params["type"], item_id)
    if row == "library" and params.get("by") == "artists":
        return api.artists(item_id, params.get("letter", ""))
    if row == "library":
        sort, order = SORTS.get(params.get("sort", "name"), SORTS["name"])
        order = {"asc": "Ascending", "desc": "Descending"}.get(params.get("order", ""), order)
        return api.items(item_id, sort, order, types=LIBRARY_TYPES.get(params.get("type", "")),
                         letter=params.get("letter", ""),
                         only={key: params.get(key, "") for key in actions.VIEW_FILTERS})
    if row == "seasons":
        return api.seasons(item_id)
    if row == "episodes":
        return api.episodes(item_id, params.get("season", ""))
    if row == "similar":
        return api.similar(item_id)
    if row == "suggestions":
        return api.suggestions()
    if row == "extras":
        return api.extras(item_id)
    if row == "collection":
        return api.items(item_id, types="children")
    if row == "person":
        return api.person_items(item_id, params.get("type", "Movie"))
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
            elif row == "tags":
                entries = list(_tags(api, params))
            elif row == "chapters":
                entries = list(_chapters(api, params))
            elif row == "media":
                entries = list(_media(api, params))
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
