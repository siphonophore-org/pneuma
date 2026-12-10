"""Keeps Pneuma's rows current: refreshes them after playback and on library changes."""
import xbmc
import xbmcgui

from resources.lib import actions
from resources.lib.jellyfin import Jellyfin
from resources.lib.source import Source

HOME = xbmcgui.Window(10000)
LIBRARY_SLOTS = 6
LIBRARY_TYPES = ("movies", "tvshows", "boxsets", "homevideos", "musicvideos", "mixed", "")


class Monitor(xbmc.Monitor):
    def onNotification(self, sender, method, data):
        if method in ("Player.OnStop", "VideoLibrary.OnUpdate"):
            actions.refresh()


class Player(xbmc.Player):
    def onPlayBackEnded(self):
        actions.refresh()

    def onPlayBackStopped(self):
        actions.refresh()


def update_status():
    # Lets the skin show the sign-in screen when there's nothing to read, and who is signed in.
    source = Source()
    HOME.setProperty("Pneuma.Ready", "true" if source.ready else "")
    HOME.setProperty("Pneuma.User", source.user_name if source.ready else "")
    HOME.setProperty("Pneuma.Server", source.server if source.ready else "")


def update_libraries():
    """Publishes up to six libraries for the tab bar and the Recently Added rows."""
    views = []
    api = Jellyfin()
    if api.ready:
        views = [v for v in api.views() if (v.get("CollectionType") or "") in LIBRARY_TYPES]
    for slot in range(1, LIBRARY_SLOTS + 1):
        view = views[slot - 1] if slot <= len(views) else {}
        prefix = "Pneuma.Library.{}.".format(slot)
        HOME.setProperty(prefix + "Id", view.get("Id", ""))
        HOME.setProperty(prefix + "Name", view.get("Name", ""))
        HOME.setProperty(prefix + "Type", view.get("CollectionType") or "")


monitor = Monitor()
player = Player()
actions.refresh()
update_status()
update_libraries()
ticks = 0
while not monitor.waitForAbort(10):
    ticks += 1
    was_ready = HOME.getProperty("Pneuma.Ready")
    update_status()
    if HOME.getProperty("Pneuma.Ready") != was_ready or ticks % 60 == 0:
        update_libraries()
        actions.refresh()
