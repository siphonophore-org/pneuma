"""Which libraries get a tab in the tab bar.

Video libraries have a tab unless switched off in Settings, and other libraries (music, books,
collections, playlists) only once switched on. Live TV has its own Live tab. The Libraries tab
lists every library either way.
"""
import xbmc
import xbmcgui

from .jellyfin import Jellyfin

HOME = xbmcgui.Window(10000)
SLOTS = 6
SHOWN_BY_DEFAULT = ("movies", "tvshows", "homevideos", "musicvideos", "mixed", "")
SQUARE = ("music", "playlists")


def kind(view):
    return view.get("CollectionType") or ""


def libraries(api=None):
    """Every library that can have a tab, in the server's order."""
    api = api or Jellyfin()
    return [v for v in api.views() if kind(v) != "livetv"] if api.ready else []


def shown(view):
    # A skin bool records a switch flipped away from the library's default.
    flipped = xbmc.getCondVisibility("Skin.HasSetting(pneuma.tab_{})".format(view["Id"]))
    return (kind(view) in SHOWN_BY_DEFAULT) != flipped


def toggle(view_id):
    xbmc.executebuiltin("Skin.ToggleSetting(pneuma.tab_{})".format(view_id), True)


def publish():
    """Fills the six library tabs with the libraries switched on."""
    views = [v for v in libraries() if shown(v)]
    for slot in range(1, SLOTS + 1):
        view = views[slot - 1] if slot <= len(views) else {}
        prefix = "Pneuma.Library.{}.".format(slot)
        changed = HOME.getProperty(prefix + "Id") != view.get("Id", "")
        HOME.setProperty(prefix + "Id", view.get("Id", ""))
        HOME.setProperty(prefix + "Name", view.get("Name", ""))
        HOME.setProperty(prefix + "Type", kind(view))
        HOME.setProperty(prefix + "Square", "true" if kind(view) in SQUARE else "")
        if changed:
            # A new library in this slot loads its grid afresh.
            HOME.clearProperty("Pneuma.Grid.{}".format(slot))
            HOME.clearProperty("Pneuma.Letter.{}".format(slot))
