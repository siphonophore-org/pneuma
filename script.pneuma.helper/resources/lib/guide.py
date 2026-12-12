"""The Live TV guide: channels down the side, programs across a time line.

The guide draws its own cells and moves its own focus. Kodi's lists can't size an item by how
long a program runs, so each program is an image and a label placed by its start and end.
"""
import datetime
import time

import xbmc
import xbmcaddon
import xbmcgui

from .ui import HOME
from . import settings
from .items import text
from .jellyfin import Jellyfin
from .source import play_path, start

ADDON = xbmcaddon.Addon("script.pneuma.helper")

# Layout, in the window's 1920x1080 coordinates.
GRID_LEFT = 340
GRID_WIDTH = 1500
GRID_TOP = 390
ROW_HEIGHT = 96
ROW_GAP = 8
ROWS = 6
WINDOW_MINUTES = 180
STEP_MINUTES = 90
PIXELS_PER_MINUTE = GRID_WIDTH / WINDOW_MINUTES
CELL_GAP = 6
# A program narrower than this is left out, as nothing in it could be read.
MIN_CELL = 64
HOURS_LOADED = 12

ACTION_LEFT, ACTION_RIGHT, ACTION_UP, ACTION_DOWN = 1, 2, 3, 4
ACTION_PAGE_UP, ACTION_PAGE_DOWN = 5, 6
ACTION_SELECT = 7
BACK_ACTIONS = (9, 10, 92, 216, 247, 257, 275, 61467, 61448)

# Python images can't keep a texture's corners, so a cell is two rounded caps around a plain middle.
CAP = 12
LEFT_CAP = "pneuma/guide/left.png"
RIGHT_CAP = "pneuma/guide/right.png"
WHITE = "pneuma/white.png"
# Python-drawn controls can't read the skin's color names, so these copy colors/defaults.xml:
# pneuma_text, pneuma_dim, pneuma_ink, pneuma_card, the airing cell, pneuma_glass_focus.
TEXT = "0xFFF5F5F7"
DIM = "0xB3F5F5F7"
INK = "0xFF111114"
CARD = "0xFF24242A"
AIRING = "0xFF34343C"
FOCUS = "0xF2F5F5F7"


def _parse(stamp):
    """Jellyfin's UTC time as seconds since the epoch."""
    if not stamp:
        return 0
    stamp = stamp.rstrip("Z").split(".")[0]
    moment = datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S")
    return moment.replace(tzinfo=datetime.timezone.utc).timestamp()


_SHAPE = ["", 0]


def clock(seconds):
    """A time the way Kodi's region shows it, without seconds. The region is read once a minute,
    not once per label."""
    if time.time() - _SHAPE[1] > 60:
        _SHAPE[:] = [xbmc.getRegion("time").replace(":%S", ""), time.time()]
    label = time.strftime(_SHAPE[0], time.localtime(seconds))
    return label[1:] if label.startswith("0") else label


def load():
    """Channels and their programs from the server, from now through the next few hours. None when
    the server gave no answer."""
    api = Jellyfin()
    channels = []
    found = api.channels(cache=True)
    if api.failed:
        return None
    for item in found:
        logo = ""
        if (item.get("ImageTags") or {}).get("Primary"):
            logo = api.image(item["Id"], "Primary", item["ImageTags"]["Primary"], 200)
        channels.append({"id": item["Id"], "name": item.get("Name", ""),
                         "number": item.get("ChannelNumber") or item.get("Number") or "", "logo": logo})
    programs = {}
    if channels:
        # Rounded to the half hour, so the Live tab and the guide share one cached request.
        now = time.time()
        now -= now % 1800
        start = datetime.datetime.fromtimestamp(now - 3600, datetime.timezone.utc)
        end = datetime.datetime.fromtimestamp(now + HOURS_LOADED * 3600, datetime.timezone.utc)
        for item in api.programs([c["id"] for c in channels], start, end, cache=True):
            programs.setdefault(item.get("ChannelId"), []).append({
                "id": item["Id"],
                "name": item.get("Name", ""),
                "episode": item.get("EpisodeTitle", ""),
                "overview": item.get("Overview", ""),
                "start": _parse(item.get("StartDate")),
                "end": _parse(item.get("EndDate")),
            })
    if api.failed:
        return None
    for listing in programs.values():
        listing.sort(key=lambda p: p["start"])
    return channels, programs


def cell(x, y, width, height, color):
    """A rounded box: caps on both ends and a plain middle."""
    width = max(width, CAP * 2)
    return [xbmcgui.ControlImage(x, y, CAP, height, LEFT_CAP, colorDiffuse=color),
            xbmcgui.ControlImage(x + CAP, y, width - CAP * 2, height, WHITE, colorDiffuse=color),
            xbmcgui.ControlImage(x + width - CAP, y, CAP, height, RIGHT_CAP, colorDiffuse=color)]


class Grid:
    """Draws the guide's channels, programs and time line. The guide window moves focus over it.
    The Live tab draws the same grid on Home, with nothing focused, so Down into the guide
    only lights a program."""

    focusable = True

    def _setup(self):
        self.channels = []
        self.programs = {}
        self.top = 0          # first channel shown
        self.row = 0          # focused channel
        self.index = 0        # focused program in that channel
        self.start = 0        # time at the grid's left edge
        self.drawn = []
        self.cells = {}
        self.focus_text = []

    def show_listing(self, channels, programs):
        self.channels = channels
        self.programs = programs

    def _add(self, controls):
        self.addControls(controls)

    def _remove(self, controls):
        self.removeControls(controls)

    def _prop(self, key, value=""):
        self.setProperty(key, value)

    def _begin(self):
        # The grid opens at the top of the current hour.
        now = time.time()
        self.start = now - now % 3600
        self.row, self.top = 0, 0
        self.index = self._near(0, self._at(0, now))
        self._draw()

    # Positions

    def _listing(self, row):
        return self.programs.get(self.channels[row]["id"], []) if 0 <= row < len(self.channels) else []

    def _at(self, row, moment):
        """The program on a channel at a moment, or the nearest one."""
        listing = self._listing(row)
        for n, program in enumerate(listing):
            if program["start"] <= moment < program["end"]:
                return n
        later = [n for n, p in enumerate(listing) if p["start"] >= moment]
        if later:
            return later[0]
        return len(listing) - 1 if listing else -1

    @staticmethod
    def _fits(program):
        """Whether a program runs long enough to get a cell. Focus only lands on one that does."""
        return (program["end"] - program["start"]) / 60 * PIXELS_PER_MINUTE - CELL_GAP >= MIN_CELL

    def _near(self, row, index, step=1):
        """The program at index when it has a cell, or the nearest one that does: first the way
        focus is moving, then the other way. The index as it is when none has one."""
        listing = self._listing(row)
        for way in (step, -step):
            n = index
            while 0 <= n < len(listing):
                if self._fits(listing[n]):
                    return n
                n += way
        return index

    def _x(self, moment):
        return GRID_LEFT + (moment - self.start) / 60 * PIXELS_PER_MINUTE

    def _focused(self):
        listing = self._listing(self.row)
        return listing[self.index] if 0 <= self.index < len(listing) else None

    # Drawing

    def _draw(self):
        if self.focus_text:
            self._remove(self.focus_text)
        if self.drawn:
            self._remove(self.drawn)
        self.drawn, self.cells, self.focus_text = [], {}, []
        if not self.channels:
            return
        end = self.start + WINDOW_MINUTES * 60
        controls = []

        # Time ruler
        for half in range(WINDOW_MINUTES // 30):
            moment = self.start + half * 1800
            controls.append(xbmcgui.ControlLabel(int(self._x(moment)) + 4, GRID_TOP - 54, 240, 40,
                                                 clock(moment), "pneuma_meta", DIM))

        for slot in range(ROWS):
            row = self.top + slot
            if row >= len(self.channels):
                break
            channel = self.channels[row]
            y = GRID_TOP + slot * (ROW_HEIGHT + ROW_GAP)
            controls += cell(96, y, GRID_LEFT - 96 - CELL_GAP, ROW_HEIGHT, CARD)
            name_width = GRID_LEFT - 96 - CELL_GAP - 48
            if channel["logo"]:
                controls.append(xbmcgui.ControlImage(116, y + 14, 120, ROW_HEIGHT - 28, channel["logo"], aspectRatio=2))
                controls.append(xbmcgui.ControlLabel(244, y, GRID_LEFT - 260, ROW_HEIGHT, str(channel["number"]),
                                                     "pneuma_card_bold", DIM, alignment=0x00000004))
            else:
                controls.append(xbmcgui.ControlLabel(120, y + 14, name_width, 34, channel["name"],
                                                     "pneuma_card_bold", TEXT))
                controls.append(xbmcgui.ControlLabel(120, y + 50, name_width, 30, str(channel["number"]),
                                                     "pneuma_small", DIM))
            for n, program in enumerate(self._listing(row)):
                if program["end"] <= self.start or program["start"] >= end:
                    continue
                left = max(self._x(program["start"]), GRID_LEFT)
                right = min(self._x(program["end"]), GRID_LEFT + GRID_WIDTH)
                width = int(right - left) - CELL_GAP
                if width < MIN_CELL:
                    continue
                airing = program["start"] <= time.time() < program["end"]
                box = cell(int(left), y, width, ROW_HEIGHT, AIRING if airing else CARD)
                title, when = self._text(int(left), y, width, program, TEXT, DIM)
                controls += box + [title, when]
                self.cells[(row, n)] = (box, title, when, airing, program)

        # Now line
        now = time.time()
        self.now_line = None
        if self.start <= now < end:
            self.now_line = xbmcgui.ControlImage(int(self._x(now)) - 1, GRID_TOP - 12, 3,
                                                 ROWS * (ROW_HEIGHT + ROW_GAP) + 4, WHITE,
                                                 colorDiffuse="0xFF" + settings.accent()[2])
            controls.append(self.now_line)
        self._add(controls)
        self.drawn = controls
        if self.focusable:
            self._light(True)
        else:
            self._describe()

    @staticmethod
    def _text(left, y, width, program, title_color, time_color):
        title = xbmcgui.ControlLabel(left + 20, y + 14, max(width - 36, 1), 36, program["name"],
                                     "pneuma_card_bold", title_color)
        when = xbmcgui.ControlLabel(left + 20, y + 52, max(width - 36, 1), 30,
                                    "{} – {}".format(clock(program["start"]), clock(program["end"])),
                                    "pneuma_small", time_color)
        return title, when

    def _light(self, on):
        """Paints the focused cell white with dark text, or back to how it was."""
        shown = self.cells.get((self.row, self.index))
        if shown:
            # A drawn label keeps its color, so the focused cell gets dark text laid over it.
            box, title, when, airing, program = shown
            for piece in box:
                piece.setColorDiffuse(FOCUS if on else (AIRING if airing else CARD))
            for label in (title, when):
                label.setVisible(not on)
            if self.focus_text:
                self._remove(self.focus_text)
                self.focus_text = []
            if on:
                x, y = box[0].getPosition()
                width = sum(piece.getWidth() for piece in box)
                self.focus_text = list(self._text(x, y, width, program, INK, INK))
                self._add(self.focus_text)
        if on:
            self._describe()

    def _describe(self):
        """Fills the title, time, overview and live properties for the focused program."""
        program = self._focused()
        if not program:
            for key in ("title", "time", "overview", "live"):
                self._prop(key)
            self._prop("title", self.channels[self.row]["name"])
            return
        channel = self.channels[self.row]
        self._prop("title", program["name"])
        self._prop("time", "  ·  ".join(x for x in (
            "{} – {}".format(clock(program["start"]), clock(program["end"])),
            program["episode"], channel["name"]) if x))
        self._prop("overview", program["overview"])
        self._prop("live", "true" if program["start"] <= time.time() < program["end"] else "")

    # Moving

    def _move_to(self, row, index):
        """Focuses a program, scrolling the grid when it's off screen."""
        listing = self._listing(row)
        if not listing:
            index = -1
        self._light(False)
        self.row, self.index = row, index
        redraw = False
        if row < self.top:
            self.top, redraw = row, True
        elif row >= self.top + ROWS:
            self.top, redraw = row - ROWS + 1, True
        program = self._focused()
        if program:
            end = self.start + WINDOW_MINUTES * 60
            if program["start"] < self.start and program["end"] <= self.start + 600:
                # Back a step, or as far as it takes to show the program's last half hour.
                shows_end = program["end"] - 1800 - program["end"] % 1800
                self.start = max(program["start"] - program["start"] % 1800,
                                 min(self.start - STEP_MINUTES * 60, shows_end))
                redraw = True
            elif program["start"] >= end - 1800:
                self.start = program["start"] - program["start"] % 1800 - 1800
                redraw = True
        if redraw:
            self._draw()
        else:
            self._light(True)

    def _anchor(self):
        """The moment Up and Down keep to: the focused program's start, or the grid's edge."""
        program = self._focused()
        return max(program["start"], self.start) if program else self.start


class Guide(Grid, xbmcgui.WindowXMLDialog):
    """The Live tab's guide with focus in it. It opens over Home with a clear top, so the tab bar
    stays in view, and Up from the first channel or Back returns to the tab."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._setup()

    def onInit(self):
        self._prop("empty", "" if self.channels else "true")
        self._begin()

    def onAction(self, action):
        action_id = action.getId()
        if action_id in BACK_ACTIONS or (action_id == ACTION_UP and self.row == 0):
            self.close()
            return
        if not self.channels:
            return
        if action_id in (ACTION_UP, ACTION_DOWN, ACTION_PAGE_UP, ACTION_PAGE_DOWN):
            step = {ACTION_UP: -1, ACTION_DOWN: 1, ACTION_PAGE_UP: -ROWS, ACTION_PAGE_DOWN: ROWS}[action_id]
            row = min(max(self.row + step, 0), len(self.channels) - 1)
            if row != self.row:
                self._move_to(row, self._near(row, self._at(row, self._anchor())))
        elif action_id in (ACTION_LEFT, ACTION_RIGHT):
            step = -1 if action_id == ACTION_LEFT else 1
            listing = self._listing(self.row)
            index = self.index + step
            # Past a program too short for a cell, on to the next one that has one.
            while 0 <= index < len(listing) and not self._fits(listing[index]):
                index += step
            if 0 <= index < len(listing):
                self._move_to(self.row, index)
        elif action_id == ACTION_SELECT:
            self._choose()

    def _choose(self):
        """Plays a channel whose program is on now. A later program says when it starts."""
        program = self._focused()
        channel = self.channels[self.row]
        if program and program["start"] > time.time():
            xbmcgui.Dialog().notification(program["name"], text(32009) % clock(program["start"]), time=3000)
            return
        self.close()
        start(play_path(channel["id"]))


class Preview(Grid):
    """The guide drawn on Home under the Live tab, shown while the tab is and the guide isn't open.
    Its heading describes the program Down lands on. It's drawn once an hour, when the listing is
    five minutes old, or after Home reloads (Home clears Pneuma.Guide.Drawn as it opens). In
    between, only the now line moves."""

    focusable = False
    SHOWN = ("String.IsEqual(Window(Home).Property(Pneuma.Tab),live) + !Window.IsVisible(PneumaGuide.xml)"
             " + !String.IsEmpty(Window(Home).Property(Pneuma.Ready))")
    DRAWN = "Pneuma.Guide.Drawn"
    STALE = 300

    def __init__(self):
        self._setup()
        self.loaded = 0
        self.hour = 0
        self.moved = 0
        self.now_line = None
        # Set by the service when it asks for a drawing, so one isn't asked for twice.
        self.busy = False

    def _add(self, controls):
        self.window = HOME
        self.window.addControls(controls)
        for control in controls:
            control.setVisibleCondition(self.SHOWN)

    def _prop(self, key, value=""):
        # Home's copy of the guide heading reads these.
        HOME.setProperty("Pneuma.Guide." + key, value)

    def _remove(self, controls):
        try:
            self.window.removeControls(controls)
        except Exception:  # a skin reload already took them
            pass

    def due(self):
        """Whether the grid needs drawing again, rather than just its now line moved."""
        if self.busy:
            return False
        now = time.time()
        return (not HOME.getProperty(self.DRAWN) or int(now // 3600) != self.hour
                or now - self.loaded > self.STALE)

    def draw(self):
        """Loads the listing and draws the grid. Runs on the service's worker, off the GUI loop."""
        try:
            now = time.time()
            listing = load()
            if listing is None and self.channels and HOME.getProperty(self.DRAWN):
                # No answer: what's drawn stays, and the server is asked again in a minute.
                self.loaded, self.hour = now - self.STALE + 60, int(now // 3600)
                return
            self.loaded, self.hour, self.moved = now, int(now // 3600), now
            self.show_listing(*(listing or ([], {})))
            self._begin()
            HOME.setProperty(self.DRAWN, "true")
        finally:
            self.busy = False

    def move_now_line(self):
        now = time.time()
        if now - self.moved < 60 or not self.now_line:
            return
        self.moved = now
        x, y = self.now_line.getPosition()
        self.now_line.setPosition(int(self._x(now)) - 1, y)


def show(channels=None, programs=None):
    """Opens the guide. Without a listing, it loads one from the server."""
    window = Guide("PneumaGuide.xml", ADDON.getAddonInfo("path"), "default", "1080i")
    if channels is None:
        xbmc.executebuiltin("ActivateWindow(busydialognocancel)")
        try:
            channels, programs = load() or ([], {})
        finally:
            xbmc.executebuiltin("Dialog.Close(busydialognocancel)")
    window.show_listing(channels, programs or {})
    window.doModal()
