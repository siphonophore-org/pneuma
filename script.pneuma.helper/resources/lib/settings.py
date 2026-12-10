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

import time

import xbmc
import xbmcaddon
import xbmcgui

from .ui import HOME, focus, wait_for
from .home_rows import ROWS
from .items import text

JELLYCON = "plugin.video.jellycon"
REV = "Pneuma.Settings.Rev"

# Home rows are on unless hidden, so a fresh install shows everything.
HOME_ROWS = [(key, label) for key, _, _, label, _ in ROWS] + [("heroplot", 32123)]
# The marks on posters, each on unless hidden.
MARKS = [("played", 32136), ("unplayed", 32137), ("favorite", 32138), ("progress", 32139)]
IMAGE_QUALITIES = [("low", 32186), ("standard", 32187), ("high", 32188), ("original", 32189)]
SORTS = [("name", 32131), ("added", 32132), ("released", 32133), ("rating", 32134)]
BITRATES = ["0.5 Mbps", "1 Mbps", "1.5 Mbps", "2 Mbps", "2.5 Mbps", "3 Mbps", "4 Mbps", "5 Mbps", "6 Mbps",
            "7 Mbps", "8 Mbps", "9 Mbps", "10 Mbps", "12 Mbps", "14 Mbps", "16 Mbps", "18 Mbps", "20 Mbps",
            "25 Mbps", "30 Mbps", "35 Mbps", "40 Mbps", "100 Mbps", "1000 Mbps", None]
# Appearance's place in the section list on the Settings page.
SECTION_APPEARANCE = 3
JUMP_BACK = [0, 5, 10, 15, 30]
# How long before an episode ends the Up next card shows. Off shows it only once the episode ends.
UP_NEXT = [0, 15, 30, 45, 60, 90, 120]
SUBTITLE_PROMPT = [32150, 32151, 32152]
# JellyCon's skip actions, in its own order: ask, skip, do nothing.
SKIP_ACTIONS = [32165, 32166, 32167]
# The accent colors, each a colors file of the skin (SKINDEFAULT is defaults.xml): file, name, color.
# Keep in step with skin.pneuma/colors.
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


def _toggle(key, label, on):
    return {"key": key, "label": text(label), "kind": "toggle", "on": on, "value": text(32180) if on else text(32145)}


def _choice(key, label, value):
    return {"key": key, "label": text(label), "kind": "choice", "value": value, "on": False}


def _action(key, label, value=""):
    return {"key": key, "label": text(label), "kind": "action", "value": value, "on": False}


def _kodi_setting(key, value=None):
    """Reads one of Kodi's own settings, or sets it when value is given."""
    method = "Settings.GetSettingValue" if value is None else "Settings.SetSettingValue"
    params = {"setting": key} if value is None else {"setting": key, "value": value}
    reply = json.loads(xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})))
    result = reply.get("result")
    return result.get("value") if isinstance(result, dict) else result


def accent():
    """The chosen accent: its colors file, name and color."""
    chosen = _kodi_setting("lookandfeel.skincolors") or "SKINDEFAULT"
    return next((a for a in ACCENTS if a[0] == chosen), ACCENTS[0])


def _swatch(entry):
    """A choice in the accent list, led by a circle of its color."""
    item = xbmcgui.ListItem(text(entry[1]))
    item.setArt({"icon": "special://home/addons/script.pneuma.helper/resources/media/accent/{}.png".format(entry[0])})
    return item


def _seconds(amount):
    return text(32144) % amount if amount else text(32145)


def _bitrate_label(index):
    names = [b or text(32153) for b in BITRATES]
    return names[index] if 0 <= index < len(names) else names[-2]


def rows(section):
    if section == "account":
        from . import signin
        return [
            _action("server", 32110, HOME.getProperty("Pneuma.Server")),
            _action("user", 32111, HOME.getProperty("Pneuma.User")),
            _action("devicename", 32114, signin.device_name()),
            _action("refresh", 32115),
            _action("signout", 32113),
        ]
    if section == "home":
        return [_toggle("home." + key, label, not xbmc.getCondVisibility("Skin.HasSetting(pneuma.hide_{})".format(key)))
                for key, label in HOME_ROWS]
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
            _choice("jumpback", 32143, _seconds(jump)),
            _choice("upnext", 32147, _seconds(int(_jc_get("play_next_trigger_time", "0") or 0))),
            _toggle("nextprompt", 32146, _jc_get("promptPlayNextEpisodePercentage_prompt", "true") == "true"),
            _choice("subprompt", 32149, text(SUBTITLE_PROMPT[min(int(_jc_get("direct_stream_sub_select", "0")), 2)])),
            _toggle("intros", 32148, _jc_get("play_cinema_intros") == "true"),
        ]
    if section == "skips":
        return [_choice("skip." + key, label, text(SKIP_ACTIONS[min(int(_jc_get(key + "_skipper_action", "0")), 2)]))
                for key, label in SKIPS]
    if section == "system":
        return [_action("kodi", 32170), _action("jellycon", 32171), _action("sysinfo", 32172), _action("power", 32173)]
    return []


def _pick(heading, options, current):
    return xbmcgui.Dialog().select(heading, options, preselect=current)


def change(key):
    """Runs the row's change, then reloads the list with focus where it was."""
    position = int(xbmc.getInfoLabel("Container(6002).CurrentItem") or 1) - 1
    if not _apply(key):
        return
    HOME.setProperty(REV, str(int(HOME.getProperty(REV) or 0) + 1))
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
    elif key.startswith("home."):
        xbmc.executebuiltin("Skin.ToggleSetting(pneuma.hide_{})".format(key[5:]), True)
        # The service works out Home's first row again.
        HOME.setProperty("Pneuma.Home.Settings", str(time.time()))
    elif key in ("titles", "backdrops") or key in dict(MARKS):
        xbmc.executebuiltin("Skin.ToggleSetting(pneuma.hide_{})".format(key))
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
        xbmc.executebuiltin("Skin.SetString(pneuma.sort,{})".format(keys[chosen]))
        for n in range(1, 8):
            HOME.clearProperty("Pneuma.Grid.{}".format(n))
    elif key == "accent":
        current = accent()
        chosen = xbmcgui.Dialog().select(text(32190), [_swatch(a) for a in ACCENTS], preselect=ACCENTS.index(current),
                                         useDetails=True)
        if chosen < 0 or ACCENTS[chosen] == current:
            return False
        position = int(xbmc.getInfoLabel("Container(6002).CurrentItem") or 1) - 1
        # Kodi reloads the skin for a new colors file, which brings Home back on its first tab. Once it
        # has, focus goes back to this row.
        _kodi_setting("lookandfeel.skincolors", ACCENTS[chosen][0])
        wait_for("!String.IsEqual(Window(Home).Property(Pneuma.Tab),settings) + Control.IsVisible(9030)", 10)
        focus(9030)
        wait_for("String.IsEqual(Window(Home).Property(Pneuma.Tab),settings)", 1)
        focus(6001)
        xbmc.executebuiltin("SetFocus(6001,{},absolute)".format(SECTION_APPEARANCE))
        wait_for("Container(6002).IsUpdating", 0.3)
        wait_for("!Container(6002).IsUpdating + Control.IsVisible(6002)", 2)
        xbmc.executebuiltin("SetFocus(6002,{},absolute)".format(position))
        return False
    elif key == "bitrate":
        names = [b or text(32153) for b in BITRATES]
        chosen = _pick(text(32140), names, int(_jc_get("max_stream_bitrate", "23")))
        if chosen < 0:
            return False
        _jc_set("max_stream_bitrate", chosen)
    elif key in ("directfile", "nextprompt", "intros"):
        setting = {"directfile": "allow_direct_file_play",
                   "nextprompt": "promptPlayNextEpisodePercentage_prompt", "intros": "play_cinema_intros"}[key]
        default = "true" if key == "nextprompt" else "false"
        _jc_set(setting, "false" if _jc_get(setting, default) == "true" else "true")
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
