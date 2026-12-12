"""A library's view options: how it sorts, which way, and which of its titles show.

One window with two lists. The options are on the left, each with what it is set to, and the choices
for the option in focus are on the right. A choice applies as it is picked, and the grid behind lists
again. Reset puts the library back as it opens.
"""
import threading

import xbmc
import xbmcaddon
import xbmcgui

from . import actions
from .items import text
from .jellyfin import Jellyfin
from .ui import HOME

ADDON_PATH = xbmcaddon.Addon("script.pneuma.helper").getAddonInfo("path")
# Kodi keeps ids under 10 in a window like this for buttons of its own.
OPTIONS, CHOICES, RESET, DISMISS, DISMISS_ALONE = 100, 200, 101, 102, 103
ACTION_BACK = (9, 10, 92)
ACTION_LEFT = 1
ACTION_MOVES = (3, 4, 5, 6)  # up, down, page up, page down
# Options whose choices the server lists: the option, and how its list is read.
SERVER_LISTS = {
    "genre": lambda api, library: api.genres(library),
    "year": lambda api, library: api.years(library),
    "tag": lambda api, library: api.filters(library, "Tags"),
    "studio": lambda api, library: api.studios(library),
    "mpaa": lambda api, library: api.filters(library, "OfficialRatings"),
}


def options_for(kind):
    """The options a library of this kind has, top to bottom: each one's key and heading."""
    rows = [("sort", 32056), ("order", 32356)]
    if kind == "music":
        rows.append(("by", 32076))
    rows += [("show", 32057), ("fav", 32058), ("genre", 32059), ("year", 32061), ("tag", 32359),
             ("studio", 32077), ("mpaa", 32360)]
    if kind in actions.VIDEO_LIBRARIES:
        rows.append(("video", 32361))
    return rows


def fixed_choices(key):
    """An option's choices as (value, label), for the options with a list of their own. None for
    one whose choices the server lists."""
    if key == "sort":
        return [(value, text(label)) for value, label in actions.VIEW_SORTS]
    if key == "order":
        return [(value, text(label)) for value, label in actions.VIEW_ORDERS]
    if key == "by":
        return [(value, xbmc.getLocalizedString(label)) for value, label in actions.VIEW_BY]
    if key == "show":
        return [(value, text(label)) for value, label in actions.VIEW_SHOWS]
    if key == "fav":
        return [(value, text(label)) for value, label in actions.VIEW_FAVORITES]
    if key == "video":
        return [(value, actions.video_label(value)) for value, _ in actions.VIEW_VIDEOS]
    return None


def value_label(key, value):
    """What an option's row shows for the value it is set to."""
    fixed = fixed_choices(key)
    if fixed is not None:
        return dict(fixed).get(value, fixed[0][1])
    return value or text(32060)


class View(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.n = ""
        self.library = ""
        self.rows = []
        self.lists = {}     # what the server listed, by option
        self.shown = None   # the option whose choices are on the right

    def onInit(self):
        self.setProperty("heading", text(32050))
        options = self.getControl(OPTIONS)
        options.reset()
        options.addItems([xbmcgui.ListItem(text(heading)) for _, heading in self.rows])
        self._values()
        self.setFocusId(OPTIONS)
        self._choices()

    # What is set

    def _saved(self):
        return actions.view_options(self.library)

    def _values(self):
        """Each option's row says what it is set to, and Reset shows while there is something to put back."""
        saved = self._saved()
        options = self.getControl(OPTIONS)
        for position, (key, _) in enumerate(self.rows):
            options.getListItem(position).setLabel2(value_label(key, saved[key]))
        changed = any(saved[key] for key in actions.VIEW_KEYS) or HOME.getProperty("Pneuma.Letter.{}".format(self.n))
        self.setProperty("changed", "true" if changed else "")

    def _key(self):
        position = self.getControl(OPTIONS).getSelectedPosition()
        return self.rows[position][0] if 0 <= position < len(self.rows) else ""

    # The choices on the right

    def _choices(self):
        """Lists the choices of the option in focus. One the server lists is asked for beside the
        window, so moving down the options never waits on it."""
        key = self._key()
        self.shown = key
        choices = fixed_choices(key)
        if choices is None and key in self.lists:
            choices = [("", text(32060))] + [(name, name) for name in self.lists[key]]
        self.setProperty("loading", "" if choices is not None else "true")
        self._fill(key, choices or [])
        if choices is None:
            threading.Thread(target=self._load, args=(key,), daemon=True).start()

    def _load(self, key):
        names = SERVER_LISTS[key](Jellyfin(), self.library)
        self.lists[key] = names
        try:
            if self.shown == key:
                self._choices()
        except RuntimeError:  # the window closed before the server answered
            pass

    def _fill(self, key, choices):
        current = self._saved().get(key, "")
        rows = self.getControl(CHOICES)
        rows.reset()
        items = []
        for value, label in choices:
            item = xbmcgui.ListItem(label)
            item.setProperty("value", value)
            item.select(value == current)
            items.append(item)
        rows.addItems(items)
        values = [value for value, _ in choices]
        if current in values:
            rows.selectItem(values.index(current))

    # Input

    def onClick(self, control_id):
        if control_id in (DISMISS, DISMISS_ALONE):
            self.close()
        elif control_id == RESET:
            HOME.setProperty("Pneuma.Letter.{}".format(self.n), "")
            actions.apply_view(self.n, self.library, {})
            self._values()
            self._choices()
            self.setFocusId(OPTIONS)
        elif control_id == OPTIONS:
            if self.getControl(CHOICES).size():
                self.setFocusId(CHOICES)
        elif control_id == CHOICES:
            item = self.getControl(CHOICES).getSelectedItem()
            key = self.shown
            if item is None or not key:
                return
            saved = self._saved()
            saved[key] = item.getProperty("value")
            actions.apply_view(self.n, self.library, saved)
            self._values()
            self._fill(key, [(self.getControl(CHOICES).getListItem(n).getProperty("value"),
                              self.getControl(CHOICES).getListItem(n).getLabel())
                             for n in range(self.getControl(CHOICES).size())])

    def onAction(self, action):
        action_id = action.getId()
        focused = self.getFocusId()
        if action_id in ACTION_BACK:
            # Back steps out of the choices first, and leaves from the options.
            if focused == CHOICES:
                self.setFocusId(OPTIONS)
            else:
                self.close()
        elif action_id in ACTION_MOVES and focused == OPTIONS and self._key() != self.shown:
            self._choices()


def show(n):
    """Opens the view options of library tab n."""
    window = View("PneumaView.xml", ADDON_PATH, "default", "1080i")
    window.n = n
    window.library = HOME.getProperty("Pneuma.Library.{}.Id".format(n))
    window.rows = options_for(HOME.getProperty("Pneuma.Library.{}.Type".format(n)))
    window.doModal()
