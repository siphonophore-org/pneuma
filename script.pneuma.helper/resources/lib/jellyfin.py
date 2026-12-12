"""Jellyfin calls Pneuma needs, with a short file cache shared across plugin runs."""
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import xbmc
import xbmcaddon
import xbmcvfs

from .source import Source, header_value, log, ssl_context, timeout_setting
from .ui import HOME

# What a card needs. Lists ask for only these, as every field costs time on large libraries.
FIELDS = ",".join([
    "Overview", "Genres", "PrimaryImageAspectRatio", "ProductionYear",
    "OfficialRating", "CommunityRating", "RunTimeTicks",
    "UserData", "SeriesId", "SeasonId", "ParentBackdropItemId",
    "ParentBackdropImageTags", "ParentLogoItemId", "ParentLogoImageTag",
    "ParentThumbItemId", "ParentThumbImageTag", "SeriesPrimaryImageTag",
    "ChildCount", "PremiereDate", "EndDate", "Status",
    "RemoteTrailers", "LocalTrailerCount",
])

# Every list asks for the card fields and one image of each kind a card draws.
LIST = {"Fields": FIELDS, "ImageTypeLimit": 1, "EnableImageTypes": "Primary,Backdrop,Thumb,Logo"}

# A library's grid lists thousands of titles at once, so it leaves out what only a row's hero or a
# page shows: plots, genres and trailers are most of what the server sends for a title.
GRID_FIELDS = ",".join(f for f in FIELDS.split(",") if f not in ("Overview", "Genres", "RemoteTrailers", "LocalTrailerCount"))
GRID = dict(LIST, Fields=GRID_FIELDS)

# Cast, streams, taglines and studios are slow to list across many items, so only one item's page asks for them.
DETAIL_FIELDS = FIELDS + ",People,MediaStreams,MediaSources,Taglines,Studios,Chapters,ProviderIds,GenreItems"

# The longest any request may take, in seconds, or None for JellyCon's own timeout. The service sets
# it: Kodi gives a service five seconds to stop, such as when the add-on updates, and stops it by
# force after that, so nothing the service asks the server may outlast that.
MAX_TIMEOUT = None

CACHE_SECONDS = 300
# One item's page reads it a few times in a row: the page, its cast row, its Play button.
ITEM_SECONDS = 20
REFRESH_PROPERTY = "Pneuma.Refresh"
# Set when the server turns the saved token away, so the service can ask for sign-in again.
UNAUTHORIZED = "Pneuma.Unauthorized"
# Channel ids travel in the request's address, so a long channel list is asked for in parts.
CHANNELS_PER_REQUEST = 50



class Jellyfin:
    def __init__(self, source=None):
        self.source = source or Source()
        profile = xbmcvfs.translatePath(xbmcaddon.Addon("script.pneuma.helper").getAddonInfo("profile"))
        self.cache_dir = os.path.join(profile, "cache")
        os.makedirs(self.cache_dir, exist_ok=True)
        self.context = ssl_context(self.source.verify)
        self.timeout = min(timeout_setting(), MAX_TIMEOUT) if MAX_TIMEOUT else timeout_setting()
        # Fresh reads skip the cache, to see whether the server changed. They still fill it.
        self.fresh = False
        # Whether a request went unanswered. An empty answer and no answer both read as nothing,
        # so callers that would clear the screen on "nothing" look here first.
        self.failed = False

    @property
    def ready(self):
        return self.source.ready

    @property
    def user(self):
        return self.source.user_id

    # Requests

    def _headers(self):
        # The same client and device JellyCon signs in as, so the server sees one Kodi, not two.
        from .signin import device_name, jellycon_version
        auth = (
            'MediaBrowser Client="Kodi JellyCon", Device="{}", DeviceId="{}", '
            'Version="{}", Token="{}"'
        ).format(header_value(device_name()), self.source.device_id, jellycon_version(), self.source.token)
        return {"Authorization": auth, "Accept": "application/json"}

    def _request(self, method, path, query=None):
        url = self.source.server + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        req = urllib.request.Request(url, headers=self._headers(), method=method)
        if method == "POST":
            req.data = b""
        with urllib.request.urlopen(req, timeout=self.timeout, context=self.context) as resp:
            body = resp.read()
        return json.loads(body) if body else {}

    def raw(self, path, query=None):
        """A file from the server as it is, such as a sheet of scrub thumbnails. None when it can't be had."""
        url = self.source.server + path + ("?" + urllib.parse.urlencode(query) if query else "")
        try:
            req = urllib.request.Request(url, headers=self._headers())
            with urllib.request.urlopen(req, timeout=self.timeout, context=self.context) as resp:
                return resp.read()
        except Exception as error:
            log("GET {} failed: {}".format(path, error))
            return None

    def trickplay(self, item_id):
        """The scrub thumbnails the server has made for a title, by version and then by width."""
        return self.get("/Items/{}".format(item_id), {"userId": self.user, "Fields": "Trickplay"},
                        seconds=ITEM_SECONDS).get("Trickplay") or {}

    def get(self, path, query=None, cache=True, seconds=CACHE_SECONDS):
        if not self.ready:
            return {}
        key = None
        if cache:
            # A change on the server clears the cache (clear_cache), so the key is just the request.
            raw = "|".join([self.source.user_id, path, json.dumps(query, sort_keys=True)])
            key = os.path.join(self.cache_dir, hashlib.sha256(raw.encode()).hexdigest() + ".json")
            try:
                if not self.fresh and time.time() - os.path.getmtime(key) < seconds:
                    with open(key, "rb") as handle:
                        return json.load(handle)
            except (OSError, ValueError):
                pass
        try:
            data = self._request("GET", path, query)
        except Exception as error:  # network, auth or server errors all mean "no rows"
            if isinstance(error, urllib.error.HTTPError) and error.code == 401:
                HOME.setProperty(UNAUTHORIZED, "true")
            log("GET {} failed: {}".format(path, error))
            self.failed = True
            return {}
        if key:
            try:
                with open(key, "w") as handle:
                    json.dump(data, handle)
            except OSError as error:  # a full or read-only disk only costs the cache
                log("cache write failed: {}".format(error))
        return data

    def post(self, path):
        """Returns whether the server took it."""
        try:
            self._request("POST", path)
            return True
        except Exception as error:
            log("POST {} failed: {}".format(path, error))
            return False

    def delete(self, path):
        """Returns whether the server took it."""
        try:
            self._request("DELETE", path)
            return True
        except Exception as error:
            log("DELETE {} failed: {}".format(path, error))
            return False

    def clear_cache(self, older_than=0):
        """Empties the cache, or with older_than only drops answers that old, which nothing reads again."""
        now = time.time()
        for name in os.listdir(self.cache_dir):
            path = os.path.join(self.cache_dir, name)
            try:
                if not older_than or now - os.path.getmtime(path) > older_than:
                    os.remove(path)
            except OSError:
                pass

    # Lists

    def resume(self, limit=24):
        return self.get("/UserItems/Resume", {
            "userId": self.user, "Limit": limit, **LIST,
            "MediaTypes": "Video",
        }).get("Items", [])

    def next_up(self, limit=24, series_id=None):
        query = {
            "userId": self.user, "Limit": limit, **LIST,
            "EnableResumable": "false", "EnableRewatching": "false",
        }
        if series_id:
            query["SeriesId"] = series_id
        return self.get("/Shows/NextUp", query).get("Items", [])

    def views(self):
        return self.get("/UserViews", {"userId": self.user}).get("Items", [])

    def latest_movies(self, limit=24):
        """The newest movies across every library."""
        data = self.get("/Items/Latest", {
            "userId": self.user, "IncludeItemTypes": "Movie", "Limit": limit, **LIST,
        })
        # A server whose libraries are all music answers with albums, whatever kinds were asked for.
        return [item for item in data if item.get("Type") == "Movie"] if isinstance(data, list) else []

    def latest_shows(self, limit=24):
        """Shows by their newest episode, so a show that just got one comes first."""
        return self.get("/Items", {
            "userId": self.user, "IncludeItemTypes": "Series", "Recursive": "true",
            "SortBy": "DateLastContentAdded", "SortOrder": "Descending", "Limit": limit,
            **LIST, "EnableTotalRecordCount": "false",
        }).get("Items", [])

    def recent(self, types, limit=24):
        """The newest titles of these kinds across every library."""
        return self.get("/Items", {
            "userId": self.user, "IncludeItemTypes": types, "Recursive": "true",
            "SortBy": "DateCreated", "SortOrder": "Descending", "Limit": limit,
            **LIST, "EnableTotalRecordCount": "false",
        }).get("Items", [])

    def home_row(self, key):
        """The titles on one of Home's rows."""
        from .home_rows import ROWS
        if key == "continue":
            return self.resume()
        if key == "nextup":
            return self.next_up()
        if key == "movies":
            return self.latest_movies()
        if key == "shows":
            return self.latest_shows()
        types = next((r[4] for r in ROWS if r[0] == key), None)
        return self.recent(types) if types else []

    def items(self, parent_id, sort="SortName", order="Ascending", types=None, letter="", only=None):
        """A whole library in one request. Without cast and streams, thousands of items take a second or two."""
        query = {
            "userId": self.user, "ParentId": parent_id, **GRID,
            "SortBy": sort, "SortOrder": order, "Recursive": "true",
            "EnableTotalRecordCount": "false",
        }
        if types == "children":
            # A collection, playlist or album lists its own children, in its own order.
            query["Recursive"] = "false"
            query.pop("SortBy")
            query.pop("SortOrder")
            types = "Movie,Series,Season,Episode,MusicVideo,Video,Audio,AudioBook,Book,BoxSet,Playlist,MusicAlbum,Folder"
        if letter == "num":
            # The letter bar's #: names that start with a number or a symbol.
            query["NameLessThan"] = "A"
        elif letter:
            query["NameStartsWith"] = letter
        query["IncludeItemTypes"] = types or "Movie,Series,BoxSet,MusicVideo,Video"
        # A library's own view options. Each is a filter the server applies itself.
        only = only or {}
        if only.get("show") in ("unwatched", "watched"):
            query["Filters"] = "IsUnplayed" if only["show"] == "unwatched" else "IsPlayed"
        if only.get("fav") in ("1", "0"):
            query["IsFavorite"] = "true" if only["fav"] == "1" else "false"
        if only.get("genre"):
            query["Genres"] = only["genre"]
        if only.get("year"):
            query["Years"] = only["year"]
        if only.get("tag"):
            query["Tags"] = only["tag"]
        if only.get("studio"):
            query["Studios"] = only["studio"]
        if only.get("mpaa"):
            query["OfficialRatings"] = only["mpaa"]
        video = only.get("video")
        if video == "4k":
            query["Is4K"] = "true"
        elif video == "hd":
            query.update(IsHD="true", Is4K="false")
        elif video == "sd":
            query["IsHD"] = "false"
        return self.get("/Items", query).get("Items", [])

    def tagged(self, kind, tag_id):
        """Every movie and show of one genre or from one studio, across the libraries."""
        return self.get("/Items", {
            "userId": self.user, "GenreIds" if kind == "genre" else "StudioIds": tag_id,
            "IncludeItemTypes": "Movie,Series", "Recursive": "true", "SortBy": "SortName", **GRID,
            "EnableTotalRecordCount": "false",
        }).get("Items", [])

    def artists(self, parent_id, letter=""):
        """The artists with albums in a music library, by name."""
        query = {"userId": self.user, "ParentId": parent_id, "SortBy": "SortName", "ImageTypeLimit": 1,
                 "EnableImageTypes": "Primary", "EnableTotalRecordCount": "false"}
        if letter == "num":
            query["NameLessThan"] = "A"
        elif letter:
            query["NameStartsWith"] = letter
        return self.get("/Artists/AlbumArtists", query).get("Items", [])

    def artist_albums(self, artist_id):
        """An artist's albums, newest first."""
        return self.get("/Items", {
            "userId": self.user, "AlbumArtistIds": artist_id, "IncludeItemTypes": "MusicAlbum",
            "Recursive": "true", "SortBy": "ProductionYear,SortName", "SortOrder": "Descending",
            **GRID, "EnableTotalRecordCount": "false",
        }).get("Items", [])

    def playlist_items(self, playlist_id):
        """A playlist's entries in its own order. Each carries the id that names its place in the list."""
        # Each entry carries its streams, so playing the playlist can name every entry's tracks.
        query = dict(GRID, userId=self.user, Fields=GRID_FIELDS + ",MediaSources")
        return self.get("/Playlists/{}/Items".format(playlist_id), query, cache=False).get("Items", [])

    def playlists(self):
        return self.get("/Items", {
            "userId": self.user, "IncludeItemTypes": "Playlist", "Recursive": "true", "SortBy": "SortName",
            "EnableImages": "false", "EnableTotalRecordCount": "false",
        }, cache=False).get("Items", [])

    def genres(self, parent_id):
        return [g.get("Name", "") for g in self.get("/Genres", {
            "userId": self.user, "ParentId": parent_id, "SortBy": "SortName", "EnableImages": "false",
            "EnableTotalRecordCount": "false",
        }).get("Items", []) if g.get("Name")]

    def sessions(self):
        """The other devices this user can play on, such as a phone or another television."""
        found = self.get("/Sessions", {"ControllableByUserId": self.user}, cache=False)
        return [s for s in found if isinstance(s, dict) and s.get("SupportsRemoteControl")
                and s.get("DeviceId") != self.source.device_id] if isinstance(found, list) else []

    def own_session(self):
        """This Kodi's session on the server, which says how the title playing is being sent."""
        found = self.get("/Sessions", {"DeviceId": self.source.device_id}, cache=False)
        return found[0] if isinstance(found, list) and found and isinstance(found[0], dict) else {}

    def filters(self, parent_id, kind):
        """A library's tags or parental ratings (kind is Tags or OfficialRatings), as the server lists them."""
        found = self.get("/Items/Filters", {"userId": self.user, "ParentId": parent_id}).get(kind) or []
        return sorted(name for name in found if name)

    def studios(self, parent_id):
        return [s.get("Name", "") for s in self.get("/Studios", {
            "userId": self.user, "ParentId": parent_id, "SortBy": "SortName", "EnableImages": "false",
            "EnableTotalRecordCount": "false",
        }).get("Items", []) if s.get("Name")]

    def years(self, parent_id):
        years = [y.get("Name", "") for y in self.get("/Years", {
            "userId": self.user, "ParentId": parent_id, "Recursive": "true", "EnableImages": "false",
        }).get("Items", []) if y.get("Name")]
        return sorted(years, reverse=True)

    def channels(self, cache=False):
        """Live TV channels, in the server's channel order."""
        return self.get("/LiveTv/Channels", {
            "userId": self.user, "EnableTotalRecordCount": "false", "EnableImageTypes": "Primary",
        }, cache=cache).get("Items", [])

    def channels_now(self):
        """Live TV channels with what each is showing now."""
        return self.get("/LiveTv/Channels", {
            "userId": self.user, "EnableTotalRecordCount": "false", "EnableImageTypes": "Primary",
            "AddCurrentProgram": "true", **LIST,
        }, cache=False).get("Items", [])

    def programs(self, channel_ids, start, end, cache=False):
        """Programs on these channels that end after start and begin before end."""
        found = []
        for first in range(0, len(channel_ids), CHANNELS_PER_REQUEST):
            found += self.get("/LiveTv/Programs", {
                "userId": self.user, "ChannelIds": ",".join(channel_ids[first:first + CHANNELS_PER_REQUEST]),
                "MinEndDate": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "MaxStartDate": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "Fields": "Overview", "EnableImages": "false", "SortBy": "StartDate",
                "EnableTotalRecordCount": "false",
            }, cache=cache).get("Items", [])
        return found

    def item(self, item_id):
        if not item_id:
            return {}
        return self.get("/Items/{}".format(item_id), {"userId": self.user, "Fields": DETAIL_FIELDS},
                        seconds=ITEM_SECONDS)

    def local_trailers(self, item_id):
        data = self.get("/Users/{}/Items/{}/LocalTrailers".format(self.user, item_id), cache=False)
        return data if isinstance(data, list) else []

    def seasons(self, series_id):
        return self.get("/Shows/{}/Seasons".format(series_id), {
            "userId": self.user, **LIST,
        }).get("Items", [])

    def episodes(self, series_id, season_id):
        return self.get("/Shows/{}/Episodes".format(series_id), {
            "userId": self.user, "SeasonId": season_id, **LIST,
        }).get("Items", [])

    def similar(self, item_id, limit=16):
        return self.get("/Items/{}/Similar".format(item_id), {
            "userId": self.user, "Limit": limit, **LIST,
        }).get("Items", [])

    def extras(self, item_id):
        """A title's special features: deleted scenes, interviews and the like."""
        data = self.get("/Items/{}/SpecialFeatures".format(item_id), {"userId": self.user, **LIST})
        return data if isinstance(data, list) else []

    def collection_of(self, item):
        """The collection a movie belongs to, or None. The server has no way to ask which collections
        hold a title, so this goes by TMDb: a movie names its TMDb collection, and a collection made
        from TMDb carries that same id."""
        wanted = (item.get("ProviderIds") or {}).get("TmdbCollection")
        if not wanted:
            return None
        sets = self.get("/Items", {
            "userId": self.user, "IncludeItemTypes": "BoxSet", "Recursive": "true",
            "Fields": "ProviderIds", "EnableTotalRecordCount": "false", "EnableImages": "false",
        }).get("Items", [])
        return next((s for s in sets if (s.get("ProviderIds") or {}).get("Tmdb") == wanted), None)

    def person_items(self, person_id, kind, limit=60):
        """What a person is in, newest first."""
        return self.get("/Items", {
            "userId": self.user, "PersonIds": person_id, "IncludeItemTypes": kind, "Recursive": "true",
            "SortBy": "PremiereDate,ProductionYear,SortName", "SortOrder": "Descending", "Limit": limit,
            **LIST, "EnableTotalRecordCount": "false",
        }).get("Items", [])

    def suggestions(self, limit=20):
        """Titles to try from the Search tab, as Jellyfin's own search suggests them: favorites
        first, then a random pick of movies, shows and artists."""
        return self.get("/Items", {
            "userId": self.user, "IncludeItemTypes": "Movie,Series,MusicArtist", "Recursive": "true",
            "SortBy": "IsFavoriteOrLiked,Random", "Limit": limit, "EnableImages": "false",
            "EnableTotalRecordCount": "false",
        }).get("Items", [])

    def search(self, term, kind, limit=40):
        """Search one kind of item, so each kind gets its own row. People and artists aren't items
        of a library, so the server has its own lists of them to search."""
        if kind in ("Person", "MusicArtist"):
            return self.get("/Persons" if kind == "Person" else "/Artists", {
                "userId": self.user, "searchTerm": term, "Limit": limit, "ImageTypeLimit": 1,
                "EnableImageTypes": "Primary", "EnableTotalRecordCount": "false",
            }, cache=False).get("Items", [])
        return self.get("/Items", {
            "userId": self.user, "SearchTerm": term, "Recursive": "true",
            "Limit": limit, **LIST, "IncludeItemTypes": kind,
        }, cache=False).get("Items", [])

    # Images

    # Settings → Appearance → Image quality: width scale (None is the original size) and JPEG quality.
    IMAGE_QUALITY = {"low": (0.75, 80), "standard": (1, 90), "high": (1.5, 95), "original": (None, 100)}

    @property
    def image_quality(self):
        if not hasattr(self, "_image_quality"):
            chosen = xbmc.getInfoLabel("Skin.String(pneuma.image_quality)") or "standard"
            self._image_quality = self.IMAGE_QUALITY.get(chosen, self.IMAGE_QUALITY["standard"])
        return self._image_quality

    def image(self, item_id, kind, tag=None, width=None, index=None):
        """An image's address. Width is the size Pneuma draws it at on a 1080p screen; Settings →
        Appearance → Image quality scales it, for sharper art on large screens or faster loading."""
        if not item_id:
            return ""
        scale, quality = self.image_quality
        url = "{}/Items/{}/Images/{}".format(self.source.server, item_id, kind)
        if index is not None:
            url += "/{}".format(index)
        query = {}
        if tag:
            query["tag"] = tag
        if width and scale:
            query["maxWidth"] = int(width * scale)
        query["quality"] = quality
        return url + "?" + urllib.parse.urlencode(query)
