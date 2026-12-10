"""Keeps Pneuma's rows current, and holds Home's backdrop still until focus settles."""
import xbmc
import xbmcgui

from resources.lib import actions
from resources.lib.jellyfin import Jellyfin
from resources.lib.player import NowPlaying
from resources.lib.source import Source

HOME = xbmcgui.Window(10000)
LIBRARY_SLOTS = 6
# Tabs are real libraries. Jellyfin's Collections view (boxsets) is left out.
LIBRARY_TYPES = ("movies", "tvshows", "homevideos", "musicvideos", "mixed", "")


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


def update_counts():
    """How many titles each Home row holds, so the skin shows a row only once it has some.
    The rows then load these same requests from the cache."""
    api = Jellyfin()
    counts = {"Continue": 0, "NextUp": 0}
    if api.ready:
        counts["Continue"] = len(api.resume())
        counts["NextUp"] = len(api.next_up())
    for slot in range(1, LIBRARY_SLOTS + 1):
        library = HOME.getProperty("Pneuma.Library.{}.Id".format(slot))
        counts["Latest.{}".format(slot)] = len(api.latest(library)) if api.ready and library else 0
    for name, count in counts.items():
        value = str(count)
        if HOME.getProperty("Pneuma.Count." + name) != value:
            HOME.setProperty("Pneuma.Count." + name, value)


# Home's backdrop changes only after focus rests on a title, so holding an arrow key
# doesn't load and crossfade a full-screen image for every card it passes.
TICK = 0.15
SETTLE_TICKS = 2
STATUS_TICKS = int(10 / TICK)
ROWS_FOCUSED = "ControlGroup(2000).HasFocus() | ControlGroup(3000).HasFocus() | ControlGroup(4000).HasFocus()"


def focused_backdrop():
    """The focused card's backdrop. Anywhere else the screen stays dark, so no title lingers behind focus."""
    if xbmc.getCondVisibility(ROWS_FOCUSED):
        return xbmc.getInfoLabel("ListItem.Art(fanart)")
    return ""


class Backdrop:
    """Shows a card's backdrop once focus rests on it, and clears it as soon as focus leaves."""

    def __init__(self):
        self.seen = None
        self.steady = 0

    def tick(self):
        if not xbmc.getCondVisibility("Window.IsActive(home)"):
            return
        image = focused_backdrop()
        if not image:
            self.seen = ""
            if HOME.getProperty("Pneuma.Backdrop"):
                HOME.clearProperty("Pneuma.Backdrop")
            return
        if image != self.seen:
            self.seen, self.steady = image, 0
            return
        self.steady += 1
        if self.steady == SETTLE_TICKS and image != HOME.getProperty("Pneuma.Backdrop"):
            HOME.setProperty("Pneuma.Backdrop", image)


# JellyCon asks for a server and user with its own dialogs when it starts signed out. While
# Pneuma's sign-in is open, those are closed so there is one sign-in, not two.
JELLYCON_PROMPTS = "Window.IsVisible(selectdialog) | Window.IsVisible(yesnodialog) | Window.IsVisible(progressdialog) | Window.IsVisible(okdialog)"
GUARD_TICKS = int(120 / TICK)


def guard_prompts():
    if HOME.getProperty("Pneuma.SignIn.Open") and xbmc.getCondVisibility(JELLYCON_PROMPTS):
        xbmc.executebuiltin("Dialog.Close(all,true)")


monitor = Monitor()
player = Player()
actions.refresh()
update_status()
update_libraries()
update_counts()
counted = HOME.getProperty(actions.REFRESH_PROPERTY)
backdrop = Backdrop()
now_playing = NowPlaying()
PLAYER_TICKS = 4
if not HOME.getProperty("Pneuma.Ready"):
    xbmc.executebuiltin("RunScript(script.pneuma.helper,action=signin)")
ticks = 0
while not monitor.waitForAbort(TICK):
    backdrop.tick()
    if ticks % PLAYER_TICKS == 0:
        now_playing.tick()
    if ticks < GUARD_TICKS:
        guard_prompts()
    ticks += 1
    if HOME.getProperty(actions.REFRESH_PROPERTY) != counted:
        counted = HOME.getProperty(actions.REFRESH_PROPERTY)
        update_counts()
    if ticks % STATUS_TICKS:
        continue
    was_ready = HOME.getProperty("Pneuma.Ready")
    update_status()
    if HOME.getProperty("Pneuma.Ready") != was_ready or ticks % (STATUS_TICKS * 60) == 0:
        update_libraries()
        actions.refresh()
