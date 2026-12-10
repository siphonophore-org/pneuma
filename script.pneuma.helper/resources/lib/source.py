"""Reads the Jellyfin server and sign-in that JellyCon has saved.

Pneuma's sign-in (signin.py) saves into the same place, so both read one session.
Signed out, rows stay empty and the skin shows its welcome screen.
"""
import hashlib
import json
import os

import xbmc
import xbmcaddon
import xbmcvfs

from .ui import HOME

JELLYCON = "plugin.video.jellycon"


class Source:
    """The server, user and token from JellyCon, or nothing."""

    def __init__(self):
        self.server = ""
        self.user_id = ""
        self.user_name = ""
        self.token = ""
        self.device_id = ""
        self.verify = True
        self._load()

    @property
    def ready(self):
        return bool(self.server and self.user_id and self.token)

    def _load(self):
        try:
            addon = xbmcaddon.Addon(JELLYCON)
        except RuntimeError:
            return
        self.server = addon.getSetting("server_address").rstrip("/")
        self.verify = addon.getSetting("verify_cert") != "false"

        # JellyCon keeps the active user on the home window and in its settings.
        user = HOME.getProperty(JELLYCON + "-user_name")
        self.user_name = user or addon.getSetting("username")

        profile = xbmcvfs.translatePath(addon.getAddonInfo("profile"))
        try:
            with open(os.path.join(profile, "auth.json"), "rb") as handle:
                users = json.load(handle)
        except (OSError, ValueError):
            return
        entry = users.get(self.user_name) or {}
        self.user_id = entry.get("user_id", "")
        self.token = entry.get("token", "")
        self.device_id = self._device_id()

    def _device_id(self):
        # Same id JellyCon sends, so the server sees one device, not two.
        guid = xbmcvfs.File(xbmcvfs.translatePath("special://temp/jellycon_guid"))
        client_id = guid.read()
        guid.close()
        if not client_id:
            return "pneuma-" + hashlib.md5(self.user_name.encode()).hexdigest()
        return "{}-{}".format(client_id, hashlib.md5(self.user_name.encode()).hexdigest())


def play_path(item_id, resume_ticks=None, shuffle=False):
    """The JellyCon path that plays an item. Ticks of 0 starts from the beginning. Shuffle plays a
    show's, season's, album's or playlist's items in random order."""
    path = "plugin://{}/?mode=PLAY&item_id={}".format(JELLYCON, item_id)
    if resume_ticks is not None:
        path += "&auto_resume={}".format(int(resume_ticks))
    if shuffle:
        path += "&action=shuffle"
    return path


def log(message, level=xbmc.LOGDEBUG):
    xbmc.log("[Pneuma] " + message, level)


def start(path):
    """Plays a path. Pneuma's own buttons choose Resume or start over, and JellyCon seeks to match,
    so Kodi's own resume question is skipped."""
    xbmc.executebuiltin("PlayMedia({},noresume)".format(path))
