"""Pneuma's settings page: one list per section, filled here, and the change behind each row.

Rows set Pneuma's own skin settings or JellyCon's settings directly, so there is one place to change
how the app looks and plays. Each row is a dict:
    key      the row's id, passed back on click
    label    string id
    kind     toggle, choice or action
    value    the current value's label, or ""
    on       for toggles, whether it is on
"""

import json
import os
import time

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from .ui import HOME, wait_for
from .home_rows import ROWS, ordered
from .items import text

JELLYCON = "plugin.video.jellycon"
REV = "Pneuma.Settings.Rev"

# Home rows are on unless hidden, so a fresh install shows everything.
HOME_ROWS = [(key, label) for key, _, _, label, _ in ROWS] + [("heroplot", 32123)]
# The marks on posters, each on unless hidden.
MARKS = [("played", 32136), ("unplayed", 32137), ("favorite", 32138), ("progress", 32139)]
IMAGE_QUALITIES = [("low", 32186), ("standard", 32187), ("high", 32188), ("original", 32189)]
SORTS = [("name", 32131), ("added", 32132), ("released", 32133), ("rating", 32134)]
# JellyCon's bitrate choices in Mbps, in its own order. The last is no limit.
BITRATES = ["0.5", "1", "1.5", "2", "2.5", "3", "4", "5", "6", "7", "8", "9", "10", "12", "14", "16", "18", "20",
            "25", "30", "35", "40", "100", "1000", None]
JUMP_BACK = [0, 5, 10, 15, 30]
# How long before an episode ends the Up next card shows. Off shows it only once the episode ends.
UP_NEXT = [0, 15, 30, 45, 60, 90, 120]
SUBTITLE_PROMPT = [32150, 32151, 32152]
# JellyCon's skip actions, in its own order: ask, skip, do nothing.
SKIP_ACTIONS = [32165, 32166, 32167]
# The accent colors: swatch, name, color. The skin reads the color from Skin.String(pneuma.accent),
# and the first is its default.
ACCENTS = [("SKINDEFAULT", 32191, "AA5CC3"), ("blue", 32192, "00A4DC"), ("cyan", 32193, "22B8CF"), ("green", 32194, "30A46C"), ("yellow", 32195, "F5B800"), ("orange", 32196, "F2711C"), ("red", 32197, "E5484D"), ("pink", 32198, "E5609A")]
SKIPS = [("intro", 32160), ("recap", 32161), ("credit", 32162), ("preview", 32163), ("commercial", 32164)]


def _jc():
    return xbmcaddon.Addon(JELLYCON)


def _jc_get(key, default=""):
    try:
        return _jc().getSetting(key) or default
    except RuntimeError:
        return default


def _jc_set(key, value):
    _jc().setSetting(key, str(value))


def set_jellycon(key, value):
    """Changes one of JellyCon's settings for the rest of the helper, which writes none itself."""
    _jc_set(key, value)


# What a fresh install starts with, so the first thing played plays on any device. AV1 and H.265
# need decoders some Kodi devices lack, and a file's own path only works where Kodi can reach it.
# Each can be switched back under Settings → Playback.
SAFE_START = {"force_transcode_av1": "true", "force_transcode_h265": "true", "allow_direct_file_play": "false"}


def safe_start():
    """Sets JellyCon's playback options to the safe start, once per install."""
    profile = xbmcvfs.translatePath(xbmcaddon.Addon("script.pneuma.helper").getAddonInfo("profile"))
    marker = os.path.join(profile, "started")
    if os.path.exists(marker):
        return
    try:
        for key, value in SAFE_START.items():
            _jc_set(key, value)
        os.makedirs(profile, exist_ok=True)
        open(marker, "w").close()
    except (RuntimeError, OSError):
        pass  # JellyCon isn't installed yet: the next start tries again


HOME_ORDER = "pneuma.home_order"


def home_order():
    """Home's rows in the viewer's order."""
    return ordered(xbmc.getInfoLabel("Skin.String({})".format(HOME_ORDER)).split(","))


# On a keyboard, Kodi sends Esc as its "previous menu", which Home has no use for, and Backspace as
# Back. This keymap makes Esc Back on Home, so both return to the tab. It names Home alone, and
# says nothing about any other key or window.
KEYMAP = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Written by Pneuma's helper each time Kodi starts: Esc is Back on Home. -->
<keymap>
  <Home>
    <keyboard>
      <escape>Back</escape>
    </keyboard>
  </Home>
</keymap>
"""


def keymap():
    """Puts Pneuma's keymap in place when it is missing or differs, and has Kodi read it."""
    folder = xbmcvfs.translatePath("special://profile/keymaps/")
    path = os.path.join(folder, "pneuma.xml")
    try:
        with open(path, encoding="utf-8") as handle:
            if handle.read() == KEYMAP:
                return
    except OSError:
        pass
    try:
        os.makedirs(folder, exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(KEYMAP)
    except OSError:
        return  # a profile that can't be written keeps Kodi's own keys
    xbmc.executebuiltin("Action(reloadkeymaps)")


def _kodi_get(setting):
    """One of Kodi's own settings, or None where this Kodi has no such setting."""
    reply = json.loads(xbmc.executeJSONRPC(json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "Settings.GetSettingValue", "params": {"setting": setting}})))
    return (reply.get("result") or {}).get("value")


def _kodi_set(setting, value):
    """Changes one of Kodi's own settings. Returns whether Kodi took it."""
    reply = json.loads(xbmc.executeJSONRPC(json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "Settings.SetSettingValue", "params": {"setting": setting, "value": value}})))
    return reply.get("result") is True


def _airplay_rows():
    """AirPlay's switch, and its password once it is on. None where this Kodi has no AirPlay."""
    on = _kodi_get("services.airplay")
    if on is None:
        return []
    found = [_toggle("airplay", 32174, on)]
    if on:
        found.append(_action("airplaypassword", 32175, text(32180) if _kodi_get("services.useairplaypassword") else text(32145)))
    return found


def _airplay():
    """Turns Kodi's AirPlay on or off. It needs Zeroconf on, so phones find this Kodi."""
    if _kodi_get("services.airplay"):
        return _kodi_set("services.airplay", False)
    if _kodi_set("services.zeroconf", True) and _kodi_set("services.airplay", True):
        return True
    xbmcgui.Dialog().notification("Pneuma", text(32178), xbmcgui.NOTIFICATION_INFO, 4000, False)
    return False


def _airplay_password():
    """Sets a password, or on a password that is set, offers to change or remove it."""
    if _kodi_get("services.useairplaypassword"):
        chosen = _pick(text(32175), [text(32176), text(32177)], 0)
        if chosen < 0:
            return False
        if chosen == 1:
            return _kodi_set("services.useairplaypassword", False)
    password = xbmcgui.Dialog().input(text(32175), option=xbmcgui.ALPHANUM_HIDE_INPUT)
    if not password:
        return False
    return _kodi_set("services.airplaypassword", password) and _kodi_set("services.useairplaypassword", True)


def _toggle(key, label, on):
    return {"key": key, "label": text(label), "kind": "toggle", "on": on, "value": text(32180) if on else text(32145)}


def _choice(key, label, value):
    return {"key": key, "label": text(label), "kind": "choice", "value": value, "on": False}


def _action(key, label, value=""):
    return {"key": key, "label": text(label), "kind": "action", "value": value, "on": False}


def accent():
    """The chosen accent: its swatch, name and color."""
    chosen = xbmc.getInfoLabel("Skin.String(pneuma.accent)").upper()
    return next((a for a in ACCENTS if a[2] == chosen), ACCENTS[0])


def _lighter(color):
    """The accent's lighter shade, about a quarter of the way to white."""
    channels = [int(color[i:i + 2], 16) for i in (0, 2, 4)]
    return "".join("{:02X}".format(c + (255 - c) * 28 // 100) for c in channels)


def _swatch(entry):
    """A choice in the accent list, led by a circle of its color."""
    item = xbmcgui.ListItem(text(entry[1]))
    item.setArt({"icon": "special://home/addons/script.pneuma.helper/resources/media/accent/{}.png".format(entry[0])})
    return item


def _seconds(amount):
    return text(32144) % amount if amount else text(32145)


def _bitrates():
    return [text(32154) % b if b else text(32153) for b in BITRATES]


def _bitrate_label(index):
    names = _bitrates()
    return names[index] if 0 <= index < len(names) else names[-2]


def rows(section):
    if section == "account":
        from . import signin
        return [
            _action("server", 32110, HOME.getProperty("Pneuma.Server")),
            _action("user", 32111, HOME.getProperty("Pneuma.User")),
            _action("devicename", 32114, signin.device_name()),
            _toggle("newaccounts", 32117, not xbmc.getCondVisibility("Skin.HasSetting(pneuma.lock_accounts)")),
            _action("refresh", 32115),
            _action("signout", 32113),
        ]
    if section == "home":
        # The rows in the order Home shows them, then how to change that order.
        labels = dict(HOME_ROWS)
        listed = [row[0] for row in home_order()] + ["heroplot"]
        return [_toggle("home." + key, labels[key], not xbmc.getCondVisibility("Skin.HasSetting(pneuma.hide_{})".format(key)))
                for key in listed] + [_action("homeorder", 32393)]
    if section == "appearance":
        quality = xbmc.getInfoLabel("Skin.String(pneuma.image_quality)") or "standard"
        return [
            _choice("accent", 32190, text(accent()[1])),
            _choice("quality", 32185, text(dict(IMAGE_QUALITIES).get(quality, 32187))),
            _toggle("backdrops", 32184, not xbmc.getCondVisibility("Skin.HasSetting(pneuma.hide_backdrops)")),
            _toggle("titles", 32135, not xbmc.getCondVisibility("Skin.HasSetting(pneuma.hide_titles)")),
        ] + [_toggle(key, label, not xbmc.getCondVisibility("Skin.HasSetting(pneuma.hide_{})".format(key)))
             for key, label in MARKS]
    if section == "libraries":
        # How libraries sort, then which show as tabs and in what order.
        from . import tabs
        current = xbmc.getInfoLabel("Skin.String(pneuma.sort)") or "name"
        return [_choice("sort", 32130, text(dict(SORTS).get(current, 32131))), _action("taborder", 32116)] + [
            dict(_toggle("tab." + view["Id"], 32012, tabs.shown(view)), label=view.get("Name", ""))
            for view in tabs.entries()]
    if section == "playback":
        jump = int(_jc_get("jump_back_amount", "15") or 0)
        return [
            _choice("bitrate", 32140, _bitrate_label(int(_jc_get("max_stream_bitrate", "23")))),
            _toggle("directfile", 32141, _jc_get("allow_direct_file_play") == "true"),
            _toggle("direct.av1", 32155, _jc_get("force_transcode_av1") != "true"),
            _toggle("direct.h265", 32156, _jc_get("force_transcode_h265") != "true"),
            _choice("jumpback", 32143, _seconds(jump)),
            _choice("upnext", 32147, _seconds(int(_jc_get("play_next_trigger_time", "0") or 0))),
            _toggle("nextprompt", 32146, _jc_get("promptPlayNextEpisodePercentage_prompt", "true") == "true"),
            _choice("subprompt", 32149, text(SUBTITLE_PROMPT[min(int(_jc_get("direct_stream_sub_select", "0")), 2)])),
            _toggle("intros", 32148, _jc_get("play_cinema_intros") == "true"),
            _toggle("remote", 32366, _jc_get("websocket_enabled", "true") == "true"),
        ]
    if section == "skips":
        return [_choice("skip." + key, label, text(SKIP_ACTIONS[min(int(_jc_get(key + "_skipper_action", "0")), 2)]))
                for key, label in SKIPS]
    if section == "system":
        return _airplay_rows() + [_action("kodi", 32170), _action("jellycon", 32171), _action("sysinfo", 32172),
                                  _action("power", 32173)]
    return []


def _pick(heading, options, current):
    return xbmcgui.Dialog().select(heading, options, preselect=current)


def change(key):
    """Runs the row's change, then reloads the list with focus where it was."""
    position = int(xbmc.getInfoLabel("Container(6002).CurrentItem") or 1) - 1
    if not _apply(key):
        return
    HOME.setProperty(REV, str(time.time()))
    # The list reloads with the new values. Focus goes back once it has.
    wait_for("Container(6002).IsUpdating", 0.3)
    wait_for("!Container(6002).IsUpdating", 2)
    xbmc.executebuiltin("SetFocus(6002,{},absolute)".format(position))


def _apply(key):
    """Makes the change. Returns False when nothing changed, so the list isn't reloaded."""
    from . import actions, signin
    if key == "taborder":
        from . import tabs
        tabs.reorder()
    elif key.startswith("tab."):
        from . import tabs
        tabs.toggle(key[4:])
        tabs.publish()
    elif key == "homeorder":
        from . import reorder
        from .ui import set_skin_string

        def save(order):
            set_skin_string(HOME_ORDER, ",".join(order))
            # The service places the rows again.
            HOME.setProperty("Pneuma.Home.Settings", str(time.time()))

        reorder.show(text(32393), [(row[0], text(row[3])) for row in home_order()], save)
    elif key.startswith("home."):
        xbmc.executebuiltin("Skin.ToggleSetting(pneuma.hide_{})".format(key[5:]), True)
        # The service works out Home's first row again.
        HOME.setProperty("Pneuma.Home.Settings", str(time.time()))
    elif key in ("titles", "backdrops") or key in dict(MARKS):
        xbmc.executebuiltin("Skin.ToggleSetting(pneuma.hide_{})".format(key), True)
    elif key == "newaccounts":
        xbmc.executebuiltin("Skin.ToggleSetting(pneuma.lock_accounts)", True)
    elif key.startswith("direct."):
        setting = "force_transcode_" + key[7:]
        _jc_set(setting, "false" if _jc_get(setting) == "true" else "true")
    elif key == "quality":
        current = xbmc.getInfoLabel("Skin.String(pneuma.image_quality)") or "standard"
        keys = [k for k, _ in IMAGE_QUALITIES]
        chosen = _pick(text(32185), [text(label) for _, label in IMAGE_QUALITIES],
                       keys.index(current) if current in keys else 1)
        if chosen < 0 or keys[chosen] == current:
            return False
        xbmc.executebuiltin("Skin.SetString(pneuma.image_quality,{})".format(keys[chosen]), True)
        # Every image address changes, so every list loads again with the new size.
        actions.refresh()
        for key, *_ in ROWS:
            HOME.setProperty("Pneuma.Refresh." + key, str(time.time()))
    elif key == "sort":
        current = xbmc.getInfoLabel("Skin.String(pneuma.sort)") or "name"
        keys = [k for k, _ in SORTS]
        chosen = _pick(text(32130), [text(label) for _, label in SORTS], keys.index(current) if current in keys else 0)
        if chosen < 0:
            return False
        xbmc.executebuiltin("Skin.SetString(pneuma.sort,{})".format(keys[chosen]), True)
        for n in range(1, 8):
            HOME.clearProperty("Pneuma.Grid.{}".format(n))
    elif key == "accent":
        current = accent()
        chosen = xbmcgui.Dialog().select(text(32190), [_swatch(a) for a in ACCENTS], preselect=ACCENTS.index(current),
                                         useDetails=True)
        if chosen < 0 or ACCENTS[chosen] == current:
            return False
        # The skin reads these live, so everything recolors in place.
        color = ACCENTS[chosen][2]
        xbmc.executebuiltin("Skin.SetString(pneuma.accent,{})".format(color), True)
        xbmc.executebuiltin("Skin.SetString(pneuma.accent.light,{})".format(_lighter(color)), True)
    elif key == "bitrate":
        chosen = _pick(text(32140), _bitrates(), int(_jc_get("max_stream_bitrate", "23")))
        if chosen < 0:
            return False
        _jc_set("max_stream_bitrate", chosen)
    elif key in ("directfile", "nextprompt", "intros"):
        setting = {"directfile": "allow_direct_file_play",
                   "nextprompt": "promptPlayNextEpisodePercentage_prompt", "intros": "play_cinema_intros"}[key]
        default = "true" if key == "nextprompt" else "false"
        _jc_set(setting, "false" if _jc_get(setting, default) == "true" else "true")
    elif key == "remote":
        _jc_set("websocket_enabled", "false" if _jc_get("websocket_enabled", "true") == "true" else "true")
        # JellyCon reads this as it starts.
        xbmcgui.Dialog().notification("Pneuma", text(32367), xbmcgui.NOTIFICATION_INFO, 4000, False)
    elif key == "jumpback":
        current = int(_jc_get("jump_back_amount", "15") or 0)
        options = [_seconds(s) for s in JUMP_BACK]
        chosen = _pick(text(32143), options, JUMP_BACK.index(current) if current in JUMP_BACK else 3)
        if chosen < 0:
            return False
        _jc_set("jump_back_amount", JUMP_BACK[chosen])
    elif key == "upnext":
        current = int(_jc_get("play_next_trigger_time", "0") or 0)
        chosen = _pick(text(32147), [_seconds(s) for s in UP_NEXT], UP_NEXT.index(current) if current in UP_NEXT else 0)
        if chosen < 0:
            return False
        _jc_set("play_next_trigger_time", UP_NEXT[chosen])
    elif key == "subprompt":
        chosen = _pick(text(32149), [text(s) for s in SUBTITLE_PROMPT], int(_jc_get("direct_stream_sub_select", "0")))
        if chosen < 0:
            return False
        _jc_set("direct_stream_sub_select", chosen)
    elif key.startswith("skip."):
        setting = key[5:] + "_skipper_action"
        label = dict(SKIPS)[key[5:]]
        chosen = _pick(text(label), [text(s) for s in SKIP_ACTIONS], int(_jc_get(setting, "0")))
        if chosen < 0:
            return False
        _jc_set(setting, chosen)
    elif key == "devicename":
        name = xbmcgui.Dialog().input(text(32114), signin.device_name())
        if not name:
            return False
        _jc_set("deviceName", name)
    elif key == "refresh":
        actions.refresh()
        return False
    elif key in ("server", "user"):
        signin.start(change_server=(key == "server"))
        return False
    elif key == "signout":
        if xbmcgui.Dialog().yesno(text(32113), text(32182) % HOME.getProperty("Pneuma.Server")):
            signin.sign_out()
        return False
    elif key == "airplay":
        return _airplay()
    elif key == "airplaypassword":
        return _airplay_password()
    elif key == "kodi":
        xbmc.executebuiltin("ActivateWindow(Settings)")
        return False
    elif key == "jellycon":
        xbmc.executebuiltin("Addon.OpenSettings({})".format(JELLYCON))
        return True
    elif key == "sysinfo":
        xbmc.executebuiltin("ActivateWindow(SystemInfo)")
        return False
    elif key == "power":
        xbmc.executebuiltin("ActivateWindow(ShutdownMenu)")
        return False
    else:
        return False
    return True
