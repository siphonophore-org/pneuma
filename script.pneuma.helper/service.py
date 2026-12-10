"""Keeps Pneuma's rows current, and holds Home's backdrop still until focus settles."""
import xbmc
import xbmcgui

from resources.lib import actions, guide, tabs
from resources.lib.home_rows import ROWS
from resources.lib.jellyfin import Jellyfin
from resources.lib.player import NowPlaying
from resources.lib.source import Source

HOME = xbmcgui.Window(10000)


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


def update_counts():
    """How many titles each Home row holds, so the skin shows a row only once it has some.
    The rows then load these same requests from the cache."""
    api = Jellyfin()
    counts = {key: (len(api.home_row(key)) if api.ready else 0) for key, *_ in ROWS}
    counts["live"] = len(api.channels()) if api.ready else 0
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
# Home's hero stays up from the tab bar and its Play button, with its title's backdrop.
HERO_SHOWN = "ControlGroup(9000).HasFocus() | ControlGroup(2050).HasFocus()"


HERO_FIELDS = {
    "Id": "ListItem.Property(pneuma.id)",
    "Logo": "ListItem.Art(clearlogo)",
    "Meta": "ListItem.Property(pneuma.meta)",
    "Plot": "ListItem.Plot",
    "Progress": "ListItem.Property(pneuma.progress)",
    "Fanart": "ListItem.Art(fanart)",
    "Played": "ListItem.Property(pneuma.played)",
    "Markable": "ListItem.Property(pneuma.markable)",
    "Favorite": "ListItem.Property(pneuma.favorite)",
    "Shuffle": "ListItem.Property(pneuma.shuffle)",
    "Trailer": "ListItem.Property(pneuma.trailer)",
}

def first_home_row():
    """The first Home row shown, where Down from the tab bar lands."""
    for key, control, *_ in ROWS:
        if xbmc.getCondVisibility("Skin.HasSetting(pneuma.hide_{})".format(key)):
            continue
        if xbmc.getCondVisibility("Integer.IsGreater(Window(Home).Property(Pneuma.Count.{}),0)".format(key)):
            return str(control)
    return ""


def hero_source():
    """Where Home's hero reads from: the focused card, the card Down from the tab bar lands on,
    or nothing new while the hero's own buttons have focus."""
    if xbmc.getCondVisibility("ControlGroup(2001).HasFocus()"):
        return "ListItem"
    if xbmc.getCondVisibility("ControlGroup(2050).HasFocus()"):
        return None
    row = first_home_row()
    return "Container({}).ListItem".format(row) if row else ""


class Hero:
    """Publishes the title Home's hero shows. A new title waits until focus rests on it, as the backdrop
    does, so the logo and facts change together with it. A change to the same title shows at once."""

    def __init__(self):
        self.seen = None
        self.steady = 0

    def tick(self):
        if HOME.getProperty("Pneuma.Tab") != "home":
            return
        source = hero_source()
        if source is None:
            return
        values = {}
        if source:
            values = {key: xbmc.getInfoLabel(label.replace("ListItem", source, 1)) for key, label in HERO_FIELDS.items()}
            subtitle = xbmc.getInfoLabel(source + ".Property(pneuma.subtitle)")
            values["Name"] = subtitle or xbmc.getInfoLabel(source + ".Label")
        title = values.get("Id", "")
        if title != HOME.getProperty("Pneuma.Hero.Id"):
            if title != self.seen:
                self.seen, self.steady = title, 0
                return
            self.steady += 1
            if self.steady < SETTLE_TICKS:
                return
        for key in list(HERO_FIELDS) + ["Name"]:
            if HOME.getProperty("Pneuma.Hero." + key) != values.get(key, ""):
                HOME.setProperty("Pneuma.Hero." + key, values.get(key, ""))


def focused_backdrop():
    """The focused card's backdrop, or on Home the hero's. Anywhere else the screen stays dark,
    so no title lingers behind focus."""
    if xbmc.getCondVisibility(ROWS_FOCUSED):
        return xbmc.getInfoLabel("ListItem.Art(fanart)")
    if HOME.getProperty("Pneuma.Tab") == "home" and xbmc.getCondVisibility(HERO_SHOWN):
        return HOME.getProperty("Pneuma.Hero.Fanart")
    return ""


class Backdrop:
    """Shows a card's backdrop once focus rests on it, and clears it as soon as focus leaves."""

    def __init__(self):
        self.seen = None
        self.steady = 0
        self.hero = Hero()

    def tick(self):
        if not xbmc.getCondVisibility("Window.IsActive(home)"):
            return
        self.hero.tick()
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
tabs.publish()
update_counts()
counted = HOME.getProperty(actions.REFRESH_PROPERTY)
backdrop = Backdrop()
live = guide.Preview()
now_playing = NowPlaying()
PLAYER_TICKS = 4
if not HOME.getProperty("Pneuma.Ready"):
    xbmc.executebuiltin("RunScript(script.pneuma.helper,action=signin)")
ticks = 0
while not monitor.waitForAbort(TICK):
    backdrop.tick()
    if HOME.getProperty("Pneuma.Tab") == "live" and xbmc.getCondVisibility("Window.IsActive(home)"):
        live.tick()
    else:
        live.loaded = 0  # drawn afresh each time the tab opens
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
        tabs.publish()
        actions.refresh()
