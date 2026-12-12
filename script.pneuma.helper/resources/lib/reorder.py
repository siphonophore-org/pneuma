"""Pneuma's reorder menu: one list, where Select picks a row up, Up and Down carry it, and Select
puts it down. Tabs and Home's rows are both arranged with it.
"""
import xbmcaddon
import xbmcgui

ADDON_PATH = xbmcaddon.Addon("script.pneuma.helper").getAddonInfo("path")
# Kodi keeps ids under 10 in a window like this for buttons of its own.
LIST, DONE = 100, 101
ACTION_BACK = (9, 10, 92)
ACTION_MOVES = (3, 4, 5, 6)  # up, down, page up, page down


def carried(entries, held, landed):
    """The entries after the one held is carried to where focus landed."""
    entries = list(entries)
    entries.insert(landed, entries.pop(held))
    return entries


class Reorder(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.heading = ""
        self.entries = []   # (key, label), in order
        self.position = 0
        self.moving = False
        self.changed = None

    def onInit(self):
        self.setProperty("heading", self.heading)
        self.getControl(LIST).reset()
        self.getControl(LIST).addItems([xbmcgui.ListItem(label) for _, label in self.entries])
        self.setFocusId(LIST)

    def _show(self):
        rows = self.getControl(LIST)
        for n, (_, label) in enumerate(self.entries):
            item = rows.getListItem(n)
            item.setLabel(label)
            item.setProperty("moving", "true" if self.moving and n == self.position else "")
        self.setProperty("moving", "true" if self.moving else "")

    def onClick(self, control_id):
        if control_id == DONE:
            self.close()
        elif control_id == LIST:
            self.position = self.getControl(LIST).getSelectedPosition()
            self.moving = not self.moving
            self._show()

    def onAction(self, action):
        action_id = action.getId()
        if action_id in ACTION_BACK:
            # Back puts down what is held, and leaves once nothing is.
            if self.moving:
                self.moving = False
                self._show()
            else:
                self.close()
        elif action_id in ACTION_MOVES and self.moving and self.getFocusId() != LIST:
            # Down past the last row reached the button. A row being carried stays in the list.
            self.setFocusId(LIST)
        elif action_id in ACTION_MOVES and self.getFocusId() == LIST:
            landed = self.getControl(LIST).getSelectedPosition()
            if self.moving and landed != self.position:
                self.entries = carried(self.entries, self.position, landed)
                self.position = landed
                self._show()
                if self.changed:
                    self.changed([key for key, _ in self.entries])
            else:
                self.position = landed


def show(heading, entries, changed=None):
    """Opens the menu over (key, label) entries and returns their keys in the order they were left.
    Changed is called with the keys after each move, so what is being arranged can follow along."""
    window = Reorder("PneumaReorder.xml", ADDON_PATH, "default", "1080i")
    window.heading, window.entries, window.changed = heading, list(entries), changed
    window.doModal()
    return [key for key, _ in window.entries]
