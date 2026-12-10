"""Which libraries get a tab in the tab bar, and in what order.

Video libraries have a tab unless switched off in Settings, and other libraries (music, books,
collections, playlists) only once switched on. When the server has Live TV, Live is one of these
tabs too, on by default. Home comes first and Libraries, Search and Settings last, so only these
tabs move. The Libraries tab lists every library either way.
"""
import xbmc
import xbmcgui

from .items import text
from .jellyfin import Jellyfin

HOME = xbmcgui.Window(10000)
SLOTS = 6
LIVE = "live"
SHOWN_BY_DEFAULT = ("movies", "tvshows", "homevideos", "musicvideos", "mixed", "", "livetv")
SQUARE = ("music", "playlists")
ORDER = "pneuma.tab_order"


def kind(view):
    return view.get("CollectionType") or ""


def entries(api=None):
    """Every tab that can be shown, in the chosen order. Ones never moved follow in the server's order."""
    api = api or Jellyfin()
    views = [v for v in api.views() if kind(v) != "livetv"] if api.ready else []
    if int(HOME.getProperty("Pneuma.Count.live") or 0) > 0:
        views.append({"Id": LIVE, "Name": text(32012), "CollectionType": "livetv"})
    order = [x for x in xbmc.getInfoLabel("Skin.String({})".format(ORDER)).split(",") if x]
    rank = {view_id: n for n, view_id in enumerate(order)}
    return sorted(views, key=lambda v: (rank.get(v["Id"], len(order)), views.index(v)))


def shown(view):
    # A skin bool records a switch flipped away from the tab's default.
    flipped = xbmc.getCondVisibility("Skin.HasSetting(pneuma.tab_{})".format(view["Id"]))
    return (kind(view) in SHOWN_BY_DEFAULT) != flipped


def toggle(view_id):
    xbmc.executebuiltin("Skin.ToggleSetting(pneuma.tab_{})".format(view_id), True)


def reorder():
    """Pick a tab, then the place it moves to. Repeats until cancelled. Only tabs that are on are
    listed, and tabs that are off keep their place after them."""
    picked = 0
    while True:
        views = entries()
        on = [v for v in views if shown(v)]
        if len(on) < 2:
            return
        names = [v.get("Name", "") for v in on]
        picked = xbmcgui.Dialog().select(text(32108), names, preselect=picked)
        if picked < 0:
            return
        place = xbmcgui.Dialog().select(text(32109) % names[picked], names, preselect=picked)
        if place < 0 or place == picked:
            continue
        on.insert(place, on.pop(picked))
        order = ",".join(v["Id"] for v in on + [v for v in views if not shown(v)])
        xbmc.executebuiltin("Skin.SetString({},{})".format(ORDER, order), True)
        publish()
        picked = place


def publish():
    """Fills the six tab slots with the tabs switched on, in order."""
    views = [v for v in entries() if shown(v)]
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
