"""Stand-ins for Kodi's Python modules, so the helper's own logic can be tested without Kodi.

Importing this module puts them in place. Strings come from the real strings files, so a test
reads what a viewer would."""
import json
import os
import re
import sys
import types

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "script.pneuma.helper"))


def _strings(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
        return {int(number): text for number, text in re.findall(r'msgctxt "#(\d+)"\nmsgid "(.*)"', handle.read())}


HELPER = _strings("script.pneuma.helper/resources/language/resource.language.en_gb/strings.po")
SKIN = _strings("skin.pneuma/language/resource.language.en_gb/strings.po")
LANGUAGES = {"eng": "English", "fre": "French", "spa": "Spanish", "jpn": "Japanese"}

# What the stand-ins answer with. A test sets these, then reads what the code did.
labels = {}
conditions = {}
builtins = []


class Window:
    stores = {}

    def __init__(self, window_id=10000):
        self.store = Window.stores.setdefault(window_id, {})

    def getProperty(self, key):
        return self.store.get(key, "")

    def setProperty(self, key, value):
        self.store[key] = value

    def clearProperty(self, key):
        self.store.pop(key, None)


class ListItem:
    def __init__(self, label="", label2="", offscreen=False):
        self.label, self.label2, self.properties, self.art = label, label2, {}, {}

    def getLabel(self):
        return self.label

    def getLabel2(self):
        return self.label2

    def setLabel2(self, value):
        self.label2 = value

    def setProperty(self, key, value):
        self.properties[key] = value

    def setProperties(self, values):
        self.properties.update(values)

    def getProperty(self, key):
        return self.properties.get(key, "")

    def setArt(self, values):
        self.art.update(values)

    def getVideoInfoTag(self):
        return types.SimpleNamespace(**{name: (lambda *args, **kwargs: None) for name in (
            "setMediaType", "setTitle", "setPlot", "setGenres", "setYear", "setMpaa", "setRating",
            "setDuration", "setTvShowTitle", "setSeason", "setEpisode", "setPlaycount", "setResumePoint")})


class PlayList:
    """Kodi's video playlist, as a list of paths a test fills."""
    paths = []

    def size(self):
        return len(self.paths)

    def clear(self):
        del self.paths[:]

    def __getitem__(self, position):
        return types.SimpleNamespace(getPath=lambda: self.paths[position])


class Addon:
    def __init__(self, addon_id="script.pneuma.helper"):
        self.settings = {}

    def getLocalizedString(self, number):
        return HELPER.get(number, "")

    def getAddonInfo(self, key):
        return "/tmp/pneuma-tests" if key in ("profile", "path") else "0.0.0"

    def getSetting(self, key):
        return self.settings.get(key, "")

    def setSetting(self, key, value):
        self.settings[key] = value


def _module(name, **members):
    module = types.ModuleType(name)
    module.__dict__.update(members)
    sys.modules[name] = module
    return module


_module("xbmc",
        LOGDEBUG=0, LOGINFO=1, LOGWARNING=2, LOGERROR=3, ENGLISH_NAME=0,
        log=lambda *args, **kwargs: None,
        getInfoLabel=lambda label: labels.get(label, ""),
        getCondVisibility=lambda condition: conditions.get(condition, False),
        executebuiltin=lambda command, wait=False: builtins.append(command),
        executeJSONRPC=lambda request: "{}",
        getLocalizedString=lambda number: SKIN.get(number, ""),
        convertLanguage=lambda code, form: LANGUAGES.get(code, ""),
        getSkinDir=lambda: "skin.pneuma",
        sleep=lambda ms: None,
        Player=lambda: types.SimpleNamespace(isPlayingVideo=lambda: False, isPlaying=lambda: False, getTime=lambda: 0.0),
        PLAYLIST_VIDEO=1, PlayList=lambda kind: PlayList(),
        Monitor=type("Monitor", (), {"waitForAbort": lambda self, seconds=0: False}))
_module("xbmcgui", Window=Window, ListItem=ListItem, NOTIFICATION_INFO="info",
        getCurrentWindowId=lambda: 10000,
        Dialog=lambda: types.SimpleNamespace(notification=lambda *args, **kwargs: None, select=lambda *args, **kwargs: -1),
        WindowXMLDialog=type("WindowXMLDialog", (), {}))
_module("xbmcaddon", Addon=Addon)
_module("xbmcvfs", translatePath=lambda path: "/tmp/pneuma-tests")
_module("xbmcplugin", setContent=lambda *args: None, addDirectoryItems=lambda *args: None,
        endOfDirectory=lambda *args, **kwargs: None)
