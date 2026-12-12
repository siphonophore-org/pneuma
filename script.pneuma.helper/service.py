"""Keeps Pneuma's rows current, and holds Home's hero and backdrop still until focus settles.

The loop on this thread only reads and writes GUI state, every 0.15 s. Anything that talks to the
server runs on one worker thread, so a slow request never stalls the hero or the backdrop.
"""
import hashlib
import queue
import sys
import threading
import time
import urllib.parse

import xbmc

from resources.lib import actions, guide, jellyfin, settings, tabs
from resources.lib.home_rows import ordered
from resources.lib.items import PLOT_HERO, clip, say
from resources.lib.jellyfin import REFRESH_PROPERTY, UNAUTHORIZED, Jellyfin
from resources.lib.player import SLEEP_AT_END, NowPlaying
from resources.lib.source import LOADING, Source, log
from resources.lib.ui import HOME, Settle, set_props

TICK = 0.15
SETTLE_TICKS = 2
STATUS_TICKS = int(10 / TICK)
PLAYER_TICKS = 4
# After playback, the server is checked a few seconds on, once it has the new progress, and again later.
CHECKS_AFTER_PLAYBACK = (3, 12)
# JellyCon changes this when its server connection hears of new or played titles, from any device.
JELLYCON_CHANGED = "plugin.video.jellycon-jellycon_widget_reload"
# Settings → Home writes this when a row is switched on or off.
HOME_SETTINGS = "Pneuma.Home.Settings"


# Work for the worker thread. A job already waiting isn't queued twice.

jobs = queue.Queue()
waiting = set()
lock = threading.Lock()


def schedule(job):
    with lock:
        if job in waiting:
            return
        waiting.add(job)
    jobs.put(job)


def work(monitor):
    while not monitor.abortRequested():
        try:
            job = jobs.get(timeout=1)
        except queue.Empty:
            continue
        with lock:
            waiting.discard(job)
        try:
            JOBS[job]()
        except Exception as error:  # one failed job never stops the worker
            log("{} failed: {}".format(job, error), xbmc.LOGWARNING)


# When to ask the server again: after playback, and after a request that went unanswered.
checks = []


# Home rows

def fingerprint(items):
    """What a row shows: its titles and each one's watched state."""
    parts = []
    for item in items:
        user = item.get("UserData") or {}
        parts.append("|".join(str(x) for x in (
            item.get("Id"), user.get("Played"), user.get("PlaybackPositionTicks"),
            user.get("IsFavorite"), user.get("UnplayedItemCount"))))
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


shown = {}


def sync_rows(fresh=False):
    """Publishes each row's count, and reloads a row only when its titles changed. A reload empties
    a row and fills it again, so rows that didn't change are left alone. Fresh skips the cache,
    to see what the server says now; either way the answer lands in the cache the rows read."""
    api = Jellyfin()
    api.fresh = fresh
    counts = {}
    changed = unanswered = False
    # Counted in the viewer's order, so Home fills from the top.
    for key, *_ in ordered(xbmc.getInfoLabel("Skin.String(pneuma.home_order)").split(",")):
        api.failed = False
        items = api.home_row(key) if api.ready else []
        if api.failed:
            # No answer isn't an empty row. The rows keep what they show, and the server is asked again
            # soon. The rest wait for that too, so a server that is away costs one request's wait.
            retry_soon()
            unanswered = True
            break
        counts[key] = len(items)
        # Each row shows as soon as it's counted, so Home doesn't wait for the last row.
        set_props("Pneuma.Count.", {key: counts[key]})
        publish_row_order()
        mark = fingerprint(items)
        if key in shown and shown[key] != mark:
            HOME.setProperty("Pneuma.Refresh." + key, str(time.time()))
            changed = True
        shown[key] = mark
    api.failed = False
    channels = api.channels(cache=True) if api.ready and not unanswered else []
    if not api.failed and not unanswered:
        counts["live"] = len(channels)
    set_props("Pneuma.Count.", counts)
    publish_row_order()
    if api.ready and not unanswered:
        # Home says it has nothing to show only once every row has been counted for whoever is signed in.
        HOME.setProperty("Pneuma.Home.Counted", "true")
    return changed


RETRY_SECONDS = 20


def retry_soon():
    """Asks the server again shortly, after a request went unanswered."""
    if not any(abs(c - (time.time() + RETRY_SECONDS)) < RETRY_SECONDS for c in checks):
        checks.append(time.time() + RETRY_SECONDS)


def check_rows():
    """After playback or a change elsewhere: when the server's rows changed, the library grids and
    pages are behind too, so everything else reloads with them. A page that is open reads its
    title again either way, so its Play button, progress and watched mark follow what was just played."""
    global counted
    if sync_rows(fresh=True):
        actions.refresh()
        counted = HOME.getProperty(REFRESH_PROPERTY)
    else:
        actions.mark_stale()
    Jellyfin().clear_cache(older_than=2 * 3600)
    shown_page = HOME.getProperty("Pneuma.Details.Id")
    if shown_page and xbmc.getCondVisibility("Window.IsActive(1150)") and not HOME.getProperty("Pneuma.Details.Loading"):
        Jellyfin().clear_cache(older_than=1)
        actions.open_details(shown_page, came_back=True)


# The hero's row of buttons. Focus sent to it lands on the first one showing.
HERO_ROW = "2050"


def publish_row_order():
    """Home's rows in the viewer's order, for Includes_HomeRows.xml: which row sits above which, the
    row Up and Down reach from each, the first, where Down from the tab bar lands, and the last
    two, which let Home stop scrolling at its end."""
    saved = xbmc.getInfoLabel("Skin.String(pneuma.home_order)").split(",")
    rows = ordered(saved)
    values = {}
    for n, (above, *_) in enumerate(rows):
        for m, (below, *_) in enumerate(rows):
            if n != m:
                values["Before.{}.{}".format(above, below)] = "true" if n < m else ""
    shown_rows = [str(control) for key, control, *_ in rows
                  if not xbmc.getCondVisibility("Skin.HasSetting(pneuma.hide_{})".format(key))
                  and int(HOME.getProperty("Pneuma.Count." + key) or 0) > 0]
    for n, control in enumerate(shown_rows):
        # Up from the first row reaches the hero's buttons, whichever of them show, and Down from the
        # last stays on it.
        values["Up." + control] = shown_rows[n - 1] if n else HERO_ROW
        values["Down." + control] = shown_rows[n + 1] if n + 1 < len(shown_rows) else control
    values.update({
        "First": shown_rows[0] if shown_rows else "",
        "Last": shown_rows[-1] if shown_rows else "",
        "BeforeLast": shown_rows[-2] if len(shown_rows) > 1 else "",
    })
    set_props("Pneuma.Home.", values)


def update_status():
    # Lets the skin show the sign-in screen when there's nothing to read, and who is signed in.
    source = Source()
    set_props("Pneuma.", {
        "Ready": "true" if source.ready else "",
        "User": source.user_name if source.ready else "",
        "Server": source.server if source.ready else "",
    })


live = guide.Preview()
now_playing = NowPlaying()
JOBS = {
    "rows": sync_rows,
    "check": check_rows,
    "tabs": tabs.publish,
    "live": live.draw,
    "player": now_playing.load,
    "thumb": now_playing.thumbnails.draw,
}


# Kodi's events

def check_soon():
    now = time.time()
    checks.extend(now + delay for delay in CHECKS_AFTER_PLAYBACK)


class Monitor(xbmc.Monitor):
    def onNotification(self, sender, method, data):
        if method in ("Player.OnStop", "VideoLibrary.OnUpdate"):
            check_soon()
        elif sender == "script.pneuma.helper" and method.endswith("signedin"):
            # Sign-in saved a session: Home shows at once, with that user's rows and tabs, and nothing
            # of whoever was here before: their search, their guide and the settings that name them.
            update_status()
            set_props("Pneuma.Search.", {"Query": ""})
            HOME.clearProperty("Pneuma.Guide.Drawn")
            HOME.clearProperty("Pneuma.Home.Counted")
            HOME.setProperty("Pneuma.Settings.Rev", str(time.time()))
            schedule("rows")
            schedule("tabs")


# The focused Pneuma title, kept while no dialog is open. Inside the context menu ListItem means the
# menu's own list, so the skin reads this to decide whether Pneuma's menu replaces Kodi's.
MENU_ID = "Pneuma.Menu.Id"
MENU_SOURCE = "[Window.IsActive(home) | Window.IsActive(1150)] + !System.HasActiveModalDialog"


def track_menu_item():
    if xbmc.getCondVisibility(MENU_SOURCE):
        item_id = xbmc.getInfoLabel("ListItem.Property(pneuma.id)")
        if HOME.getProperty(MENU_ID) != item_id:
            HOME.setProperty(MENU_ID, item_id)


# Set once Kodi shows the first frame, so the skip button never shows over a loading screen.
STARTED = "Pneuma.Player.Started"


class Player(xbmc.Player):
    def onPlayBackStarted(self):
        HOME.clearProperty(STARTED)
        # A video started some other way, such as Up next, gets the loading screen too.
        if not HOME.getProperty(LOADING) and self.isPlayingVideo():
            HOME.setProperty(LOADING, str(time.time()))

    def onAVStarted(self):
        HOME.setProperty(STARTED, "true")
        HOME.clearProperty(LOADING)

    def onPlayBackEnded(self):
        HOME.clearProperty(STARTED)
        HOME.clearProperty(LOADING)
        check_soon()

    def onPlayBackStopped(self):
        HOME.clearProperty(STARTED)
        HOME.clearProperty(LOADING)
        # A title the viewer stopped ends a sleep timer set to its end. One that ran out keeps it,
        # for the episode that follows on its own.
        HOME.clearProperty(SLEEP_AT_END)
        check_soon()

    def onPlayBackError(self):
        HOME.clearProperty(STARTED)
        if HOME.getProperty(LOADING):
            say(32036)
        HOME.clearProperty(LOADING)


# The loading screen ends with the first frame. When nothing comes, such as a choice backed out of
# or a server that doesn't answer, it ends once Kodi has been idle a while, or after a minute. JellyCon asks the server how to play
# a title before Kodi shows any sign of it, so the idle rule waits out that quiet stretch.
LOADING_GRACE, LOADING_LIMIT = 20, 60
LOADING_IDLE = "!Player.HasMedia + !Window.IsVisible(busydialog) + !Window.IsVisible(busydialognocancel) + !System.HasActiveModalDialog"


class Loading:
    def __init__(self):
        self.settle = Settle(int(2 / TICK))
        self.pressed = Settle(int(15 / TICK))

    def tick(self):
        # A pressed card's spinner clears when the helper finishes. If the helper never ran, it clears here.
        opening = HOME.getProperty("Pneuma.Opening") + HOME.getProperty("Pneuma.Player.Pending")
        if self.pressed.settled(opening) and opening:
            HOME.clearProperty("Pneuma.Opening")
            HOME.clearProperty("Pneuma.Player.Pending")
        since = HOME.getProperty(LOADING)
        if not since:
            return
        waited = time.time() - float(since)
        idle = self.settle.settled(xbmc.getCondVisibility(LOADING_IDLE)) and self.settle.seen
        if waited > LOADING_LIMIT or (waited > LOADING_GRACE and idle):
            HOME.clearProperty(LOADING)
            say(32036)


# Leaving the player stops the video, so nothing plays on behind Home. Kodi keeps playing when Back
# leaves its player window, so a video still going with that window gone for a moment is stopped
# here. Stopping from the window's own unload would close Home along with it.
LEFT_PLAYER = ("Player.HasVideo + !Window.IsActive(fullscreenvideo)"
               " + !String.IsEmpty(Window(Home).Property(Pneuma.Player.Started))")
LEFT_PLAYER_TICKS = 5


class LeftPlayer:
    def __init__(self):
        self.settle = Settle(LEFT_PLAYER_TICKS)

    def tick(self):
        if self.settle.settled(xbmc.getCondVisibility(LEFT_PLAYER)) and self.settle.seen:
            self.settle.steady = 0
            xbmc.executebuiltin("PlayerControl(Stop)")


# Home's hero and backdrop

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
    "Playable": "ListItem.Property(pneuma.playable)",
    "Trailer": "ListItem.Property(pneuma.trailer)",
}
# A shown title is read again now and then, as a reload can change its progress or state.
HERO_REREAD_TICKS = int(2 / TICK)


HERO_BUTTONS = "ControlGroup(2050).HasFocus()"


def hero_source():
    """Where Home's hero reads from: the focused card, or the first row's card, which is the one
    Down lands on from the tab bar and from the hero's own buttons."""
    if xbmc.getCondVisibility("ControlGroup(2001).HasFocus()"):
        return "ListItem"
    row = HOME.getProperty("Pneuma.Home.First")
    return "Container({}).ListItem".format(row) if row else ""


class Hero:
    """Publishes the title Home's hero shows. While focus moves only the title's id is read; the rest
    is read once it settles, so the logo and facts change together with the backdrop."""

    def __init__(self):
        self.settle = Settle(SETTLE_TICKS)
        self.ticks = 0

    def tick(self):
        if HOME.getProperty("Pneuma.Tab") != "home":
            return
        source = hero_source()
        self.ticks += 1
        title = xbmc.getInfoLabel(source + ".Property(pneuma.id)") if source else ""
        if not title and xbmc.getCondVisibility(HERO_BUTTONS):
            # The row under the hero is reloading, after its title was played or marked. The hero
            # holds what it shows until the row is back, or its buttons would hide from under focus.
            return
        if title != HOME.getProperty("Pneuma.Hero.Id"):
            if not self.settle.settled(title):
                return
        elif self.ticks % HERO_REREAD_TICKS:
            return
        values = {key: "" for key in HERO_FIELDS}
        values["Name"] = ""
        if source:
            values = {key: xbmc.getInfoLabel(label.replace("ListItem", source, 1)) for key, label in HERO_FIELDS.items()}
            values["Plot"] = clip(values["Plot"], PLOT_HERO)
            values["Name"] = (xbmc.getInfoLabel(source + ".Property(pneuma.subtitle)")
                              or xbmc.getInfoLabel(source + ".Label"))
        set_props("Pneuma.Hero.", values)


# Settings → Appearance can keep backdrops to Home's hero: its tab bar, buttons and first row.
HERO_ONLY = "Skin.HasSetting(pneuma.hide_backdrops)"


def focused_backdrop():
    """The focused card's backdrop, or on Home the hero's. Anywhere else the screen stays dark,
    so no title lingers behind focus."""
    if xbmc.getCondVisibility(ROWS_FOCUSED):
        first = HOME.getProperty("Pneuma.Home.First")
        if xbmc.getCondVisibility(HERO_ONLY) and not (first and xbmc.getCondVisibility("Control.HasFocus({})".format(first))):
            return ""
        return xbmc.getInfoLabel("ListItem.Art(fanart)")
    if HOME.getProperty("Pneuma.Tab") == "home" and xbmc.getCondVisibility(HERO_SHOWN):
        return HOME.getProperty("Pneuma.Hero.Fanart")
    return ""


class Backdrop:
    """Shows a card's backdrop once focus rests on it, and clears it as soon as focus leaves."""

    def __init__(self):
        self.settle = Settle(SETTLE_TICKS)
        self.hero = Hero()

    def tick(self):
        if not xbmc.getCondVisibility("Window.IsActive(home)"):
            return
        self.hero.tick()
        image = focused_backdrop()
        if not image:
            self.settle.settled("")
            set_props("Pneuma.", {"Backdrop": ""})
        elif image == HOME.getProperty("Pneuma.Hero.Fanart") or self.settle.settled(image):
            # The hero's own backdrop comes back with the hero. A card's waits for focus to rest.
            set_props("Pneuma.", {"Backdrop": image})


# JellyCon asks for a server and user with its own dialogs when it starts signed out. While
# Pneuma's sign-in is open, those are closed so there is one sign-in, not two.
JELLYCON_PROMPTS = "Window.IsVisible(selectdialog) | Window.IsVisible(yesnodialog) | Window.IsVisible(progressdialog) | Window.IsVisible(okdialog)"
GUARD_TICKS = int(120 / TICK)


def guard_prompts():
    if HOME.getProperty("Pneuma.SignIn.Asking"):
        return
    if HOME.getProperty("Pneuma.SignIn.Open") and xbmc.getCondVisibility(JELLYCON_PROMPTS):
        for name in ("selectdialog", "yesnodialog", "progressdialog", "okdialog"):
            xbmc.executebuiltin("Dialog.Close({},true)".format(name))


# Where Down from each tab lands.
TAB_BODIES = {"search": 4010, "libraries": 7001, "settings": 6001}


def tab_body(tab):
    if tab == "home":
        return HOME.getProperty("Pneuma.Home.First")
    if tab.startswith("lib") and tab[3:].isdigit():
        return "300" + tab[3:]
    return TAB_BODIES.get(tab)


def prepare_tab(tab):
    """What a tab needs as it shows: a library grid lists the first time, and lists again under what
    it shows when something changed while it was out of sight."""
    if tab.startswith("lib") and tab[3:].isdigit():
        n = tab[3:]
        if not HOME.getProperty("Pneuma.Grid." + n):
            actions.letter(n, "", init=True)
        elif HOME.getProperty("Pneuma.Grid.{}.Stale".format(n)):
            actions.reload_grid(n)
        HOME.setProperty("Pneuma.Letter.Current", HOME.getProperty("Pneuma.Letter." + n))


# Search's body is its text field, which has no items to wait for.
BODY_READY = "Control.IsVisible({0}) + Integer.IsGreater(Container({0}).NumItems,0)"
ENTER_SECONDS = 4


class TabSwitch:
    """Keeps the tab on screen ready, and shows the tabs the skin leaves to it.

    The skin shows a tab in the same frame as focus reaches it when the tab's content is in memory.
    A library tab that hasn't loaded is named in Pneuma.TabNext and shows once focus has rested on
    it for a tick, so passing over it loads nothing.

    Down and Select show any tab at once from the skin. When it wasn't on screen, the skin names it
    in Pneuma.TabEnter, and focus goes into it from here once it can take focus. Nothing here
    waits: each tick looks once and moves on."""

    def __init__(self):
        self.seen = None
        self.pending = False
        self.shown = None
        self.entering = None

    def enter(self):
        tab = HOME.getProperty("Pneuma.TabEnter")
        if tab:
            HOME.clearProperty("Pneuma.TabEnter")
            body = tab_body(tab)
            self.entering = (body, time.time() + ENTER_SECONDS) if body else None
        if not self.entering:
            return
        body, deadline = self.entering
        if time.time() > deadline or not xbmc.getCondVisibility("ControlGroup(9000).HasFocus()"):
            self.entering = None
            return
        ready = "Control.IsVisible({})".format(body) if tab_body("search") == body else BODY_READY.format(body)
        if xbmc.getCondVisibility(ready):
            xbmc.executebuiltin("SetFocus({})".format(body))
            self.entering = None

    def tick(self):
        tab = HOME.getProperty("Pneuma.Tab")
        if tab != self.shown:
            # However the tab came to show, from the skin or from here, it is made ready once.
            self.shown = tab
            prepare_tab(tab)
        self.enter()
        wanted = HOME.getProperty("Pneuma.TabNext")
        if wanted != self.seen:
            self.seen, self.pending = wanted, True
            return
        if not self.pending:
            return
        self.pending = False
        if not wanted or wanted == tab:
            return
        if not xbmc.getCondVisibility("Window.IsActive(home) + ControlGroup(9000).HasFocus()"):
            return
        HOME.setProperty("Pneuma.Tab", wanted)


# Signed out, Home shows only the welcome screen's two buttons. Home opens with focus on the tab bar,
# which is hidden then and can't take it, so focus is put on Sign in whenever neither button has it.
WELCOME_UNFOCUSED = ("Window.IsActive(home) + !System.HasActiveModalDialog + !ControlGroup(5000).HasFocus()"
                     " + String.IsEmpty(Window(Home).Property(Pneuma.Ready))"
                     " + String.IsEmpty(Window(Home).Property(Pneuma.SignIn.Open))")


def keep_welcome_focus():
    if xbmc.getCondVisibility(WELCOME_UNFOCUSED):
        xbmc.executebuiltin("SetFocus(5001)")


# Signed in, focus always belongs to the tab bar or to the body of the tab that shows. Kodi leaves
# focus on a control that hides from under it, so no key does anything: a row that emptied, or the
# Settings list when sign-in was opened from it and Home came back on another tab. A hidden group
# still counts as focused, so only the shown tab's own group is accepted. When focus has been
# elsewhere for a moment, it returns to the tab bar.
FOCUS_BASE = ("Window.IsActive(home) + !System.HasActiveModalDialog"
              " + !String.IsEmpty(Window(Home).Property(Pneuma.Ready))"
              " + String.IsEmpty(Window(Home).Property(Pneuma.SignIn.Open))"
              " + !ControlGroup(9000).HasFocus() + !Control.HasFocus(9099)")
TAB_GROUPS = {"home": (2000, 2050), "search": (4000,), "libraries": (7000,), "live": (8000,), "settings": (6000,)}
TAB_BUTTONS = {"home": 9001, "libraries": 9025, "lib7": 9025, "search": 9020, "settings": 9030}


class KeepFocus:
    def __init__(self):
        self.settle = Settle(4)

    def lost(self, tab):
        groups = TAB_GROUPS.get(tab) or (3000,)
        return xbmc.getCondVisibility(FOCUS_BASE + "".join(" + !ControlGroup({}).HasFocus()".format(group) for group in groups))

    def tick(self):
        tab = HOME.getProperty("Pneuma.Tab") or "home"
        if self.settle.settled(self.lost(tab)) and self.settle.seen:
            self.settle.steady = 0
            button = TAB_BUTTONS.get(tab) or ("901" + tab[3:] if tab.startswith("lib") and tab[3:].isdigit() else 9001)
            if not xbmc.getCondVisibility("Control.IsVisible({})".format(button)):
                button = 9001
            xbmc.executebuiltin("SetFocus({})".format(button))


# The Search tab's rows list what Pneuma.Search.Query names. It follows the search field once
# typing pauses, so a search runs once and not once per letter.
SEARCH_FIELD = "Control.GetLabel(4010).index(1)"
SEARCH_TICKS = 3


class Search:
    # Kodi lists a row again only while it shows, and rows with no results are hidden. A new search
    # shows every row, unseen, for this many ticks: long enough for each to ask for its results.
    LOADING_TICKS = 4

    def __init__(self):
        self.settle = Settle(SEARCH_TICKS)
        self.query = None
        self.loading = 0

    def tick(self):
        if HOME.getProperty("Pneuma.Tab") != "search" or not xbmc.getCondVisibility("Window.IsActive(home)"):
            return
        typed = xbmc.getInfoLabel(SEARCH_FIELD).strip()
        if self.loading:
            self.loading -= 1
            if not self.loading:
                HOME.clearProperty("Pneuma.Search.Loading")
        if self.settle.settled(typed) and typed != self.query:
            self.query = typed
            self.loading = self.LOADING_TICKS
            set_props("Pneuma.Search.", {"Query": urllib.parse.quote(typed, safe=""), "Loading": "true" if typed else ""})


SKIN = "skin.pneuma"


def wait_for_skin(monitor):
    """Waits until Pneuma is Kodi's skin. Its windows need the skin, so nothing runs before that.

    Right after a switch Kodi asks whether to keep the skin. Pneuma waits for that answer too, so
    sign-in doesn't open over it and the prompt guard doesn't close it."""
    if xbmc.getSkinDir() == SKIN:
        return
    while xbmc.getSkinDir() != SKIN or xbmc.getCondVisibility("Window.IsVisible(yesnodialog)"):
        if monitor.waitForAbort(1):
            sys.exit()


# Kodi stops a service by force five seconds after asking it to stop. No request of the service's
# outlasts that, and one that runs out of time is asked again later.
jellyfin.MAX_TIMEOUT = 4
monitor = Monitor()
player = Player()
wait_for_skin(monitor)
settings.safe_start()
settings.keymap()
threading.Thread(target=work, args=(monitor,), daemon=True).start()
actions.refresh()
update_status()
# JellyCon names the signed-in user a moment after Kodi starts, though its saved settings usually
# say who it is at once. A short wait covers the gap before Pneuma decides to ask for a sign-in.
for _ in range(4):
    if HOME.getProperty("Pneuma.Ready") or monitor.waitForAbort(1):
        break
    update_status()
schedule("rows")
schedule("tabs")
counted = HOME.getProperty(REFRESH_PROPERTY)
home_settings = HOME.getProperty(HOME_SETTINGS)
jellycon_changed = HOME.getProperty(JELLYCON_CHANGED)
backdrop = Backdrop()
tab_switch = TabSwitch()
search = Search()
left_player = LeftPlayer()
keep_focus = KeepFocus()
loading = Loading()
if not HOME.getProperty("Pneuma.Ready"):
    xbmc.executebuiltin("RunScript(script.pneuma.helper,action=signin)")
ticks = 0
stale_signin = 0
while not monitor.waitForAbort(TICK):
    if xbmc.getSkinDir() != SKIN:
        wait_for_skin(monitor)
        actions.refresh()
    ticks += 1
    try:
        track_menu_item()
        keep_welcome_focus()
        keep_focus.tick()
        tab_switch.tick()
        search.tick()
        left_player.tick()
        loading.tick()
        backdrop.tick()
    except Exception as error:  # one bad tick never ends the loop that everything on screen leans on
        log("loop: {}".format(error), xbmc.LOGWARNING)
    try:
        # Sign-in marks itself open. If its script died, the mark goes once its window is gone.
        if ticks % STATUS_TICKS == 1 and HOME.getProperty("Pneuma.SignIn.Open") and not xbmc.getCondVisibility("Window.IsVisible(PneumaSignIn.xml)"):
            stale_signin += 1
            if stale_signin > 1:
                HOME.clearProperty("Pneuma.SignIn.Open")
                stale_signin = 0
        elif ticks % STATUS_TICKS == 1:
            stale_signin = 0
        # The preview under the Live tab, while the guide itself isn't open over it.
        if HOME.getProperty("Pneuma.Tab") == "live" and xbmc.getCondVisibility(
                "Window.IsActive(home) + !Window.IsVisible(PneumaGuide.xml)"):
            if live.due():
                live.busy = True
                schedule("live")
            else:
                live.move_now_line()
        if ticks % PLAYER_TICKS == 0 and now_playing.tick():
            schedule("player")
        if now_playing.thumbnail_due():
            schedule("thumb")
        if HOME.getProperty(UNAUTHORIZED):
            # The server turned the token away. Sign-in checks, and asks again when it's dead.
            HOME.clearProperty(UNAUTHORIZED)
            xbmc.executebuiltin("RunScript(script.pneuma.helper,action=expired)")
        if ticks < GUARD_TICKS:
            guard_prompts()
        if checks and time.time() >= min(checks):
            checks[:] = [c for c in checks if c > time.time()]
            schedule("check")
        if HOME.getProperty(REFRESH_PROPERTY) != counted:
            # Changed elsewhere, such as watched marked from a menu: the cache is gone, so this reads fresh.
            counted = HOME.getProperty(REFRESH_PROPERTY)
            schedule("rows")
        if HOME.getProperty(JELLYCON_CHANGED) != jellycon_changed:
            jellycon_changed = HOME.getProperty(JELLYCON_CHANGED)
            schedule("check")
        if HOME.getProperty(HOME_SETTINGS) != home_settings:
            home_settings = HOME.getProperty(HOME_SETTINGS)
            publish_row_order()
        if ticks % STATUS_TICKS:
            continue
        was_ready = HOME.getProperty("Pneuma.Ready")
        update_status()
        if HOME.getProperty("Pneuma.Ready") != was_ready:
            actions.refresh()
            schedule("tabs")
        elif ticks % (STATUS_TICKS * 60) == 0:
            schedule("tabs")
            schedule("check")
    except Exception as error:  # the same for everything else a tick does
        log("loop: {}".format(error), xbmc.LOGWARNING)
