"""Small shared pieces for talking to Kodi's GUI: Home's window, waiting on a condition, focusing
once a control shows, writing window properties, and holding still until a value settles."""
import xbmc
import xbmcgui

HOME = xbmcgui.Window(10000)


def wait_for(condition, timeout=1.0, step=25):
    """Waits until a skin condition holds, up to timeout seconds. Returns whether it did."""
    for _ in range(int(timeout * 1000 / step)):
        if xbmc.getCondVisibility(condition):
            return True
        xbmc.sleep(step)
    return xbmc.getCondVisibility(condition)


def focus(control, timeout=1.0):
    """Focuses a control once the skin shows it. Focus sent to a control that isn't visible yet is lost."""
    wait_for("Control.IsVisible({})".format(control), timeout)
    xbmc.executebuiltin("SetFocus({})".format(control))


def set_props(prefix, values, window=HOME):
    """Writes window properties, touching only the ones that changed, so the skin redraws nothing else."""
    for key, value in values.items():
        value = "" if value is None else str(value)
        if window.getProperty(prefix + key) != value:
            window.setProperty(prefix + key, value)


class Settle:
    """Says when a value has stayed the same for a few ticks, so a held arrow key doesn't load
    everything it passes."""

    def __init__(self, ticks):
        self.ticks = ticks
        self.seen = None
        self.steady = 0

    def settled(self, value):
        if value != self.seen:
            self.seen, self.steady = value, 0
            return False
        self.steady += 1
        return self.steady >= self.ticks


def set_skin_string(name, value):
    """Saves a skin string whole. Kodi splits what a builtin is given at each comma, so the value
    goes in quotes, and holds none of its own."""
    value = value.replace('"', "'").rstrip("\\")
    xbmc.executebuiltin('Skin.SetString({},"{}")'.format(name, value), True)
