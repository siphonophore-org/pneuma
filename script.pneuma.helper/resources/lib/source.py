"""Reads the Jellyfin server and sign-in that JellyCon has saved.

Pneuma's sign-in (signin.py) saves into the same place, so both read one session.
Signed out, rows stay empty and the skin shows its welcome screen.
"""
import hashlib
import json
import os
import ssl
import time
import urllib.parse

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
        self.verify = verify_setting()

        # JellyCon keeps the active user on the home window and in its settings.
        user = HOME.getProperty(JELLYCON + "-user_name")
        self.user_name = user or addon.getSetting("username")

        profile = xbmcvfs.translatePath(addon.getAddonInfo("profile"))
        try:
            with open(os.path.join(profile, "auth.json"), "rb") as handle:
                users = json.load(handle)
        except OSError:  # signed out: JellyCon hasn't saved anyone
            return
        except ValueError as error:
            log("JellyCon's saved sign-in can't be read: {}".format(error), xbmc.LOGWARNING)
            return
        entry = users.get(self.user_name) if isinstance(users, dict) else None
        if not isinstance(entry, dict):
            entry = {}
        self.user_id = entry.get("user_id", "")
        self.token = entry.get("token", "")
        self.device_id = self._device_id()

    def _device_id(self):
        # Same id JellyCon sends, so the server sees one device, not two.
        guid = xbmcvfs.File(xbmcvfs.translatePath("special://temp/jellycon_guid"))
        client_id = guid.read()
        guid.close()
        return "{}-{}".format(client_id or "pneuma", device_suffix(self.user_name))


def play_path(item_id, resume_ticks=None, shuffle=False, tracks=None, version=""):
    """The JellyCon path that plays an item. Ticks of 0 starts from the beginning. Shuffle plays a
    show's, season's, album's or playlist's items in random order. Tracks is the audio and subtitle
    stream to use when the server transcodes, so JellyCon has no need to ask."""
    path = "plugin://{}/?mode=PLAY&item_id={}".format(JELLYCON, item_id)
    if resume_ticks is not None:
        path += "&auto_resume={}".format(int(resume_ticks))
    if shuffle:
        path += "&action=shuffle"
    if tracks:
        path += "&audio_stream_index={}&subtitle_stream_index={}".format(*tracks)
    if version:
        # One of a title's versions, such as its 4K file, picked on its page.
        path += "&media_source_id={}".format(version)
    return path


# The audio and subtitle streams a title was started with, as "item:audio,subtitle". It names its
# title, as JellyCon starts the next episode itself and that one has its own streams.
TRACKS = "Pneuma.Player.Tracks"
NO_SUBTITLES = -1


def default_tracks(item):
    """The audio and subtitle streams Jellyfin picks for this user: their language and subtitle
    preferences, applied by the server. No subtitles is -1."""
    source = (item.get("MediaSources") or [{}])[0]
    streams = source.get("MediaStreams") or item.get("MediaStreams") or []
    audio = source.get("DefaultAudioStreamIndex")
    if audio is None:
        audio = next((s["Index"] for s in streams if s.get("Type") == "Audio"), None)
    if audio is None:
        return None
    subtitle = source.get("DefaultSubtitleStreamIndex")
    return audio, NO_SUBTITLES if subtitle is None else subtitle


def device_suffix(user_name):
    """The part of the device id that names the user, made as JellyCon makes it: the MD5 of the
    user name. It has to match JellyCon's exactly, or the server sees two devices and a sign-in
    saved for one doesn't belong to the other. It labels a device and protects nothing, so MD5's
    weakness as a security hash doesn't come into it. Kodi 21 builds for Windows and Xbox before
    21.3 run Python 3.8, which has no usedforsecurity, so the call is made the way JellyCon makes it."""
    return hashlib.md5(user_name.encode()).hexdigest()  # nosec - a label, not a secret


def header_value(words):
    """Text made safe for a request header. Headers carry Latin-1 only and the value sits in quotes,
    so anything else is percent-encoded, which Jellyfin decodes."""
    return urllib.parse.quote(words, safe=" !#$&'()*+,-./:;=?@[]^_`{|}~")


def ssl_context(verify):
    """None checks the server's certificate. JellyCon's setting can switch the check off, for a
    server with a self-signed one."""
    return None if verify else ssl._create_unverified_context()


def jellycon_setting(key, default=""):
    """One of JellyCon's own settings. Where JellyCon has a setting for something, Pneuma reads
    JellyCon's and keeps none of its own, so the two never disagree."""
    try:
        return xbmcaddon.Addon(JELLYCON).getSetting(key) or default
    except RuntimeError:
        return default


def verify_setting():
    return jellycon_setting("verify_cert", "true") != "false"


def timeout_setting():
    """How long a request may take: JellyCon's "HTTP timeout seconds"."""
    try:
        return max(5, int(float(jellycon_setting("http_timeout", "60"))))
    except ValueError:
        return 60


def quiet_setting():
    """JellyCon's "Suppress notifications for connection errors"."""
    return jellycon_setting("suppressErrors", "false") == "true"


def log(message, level=xbmc.LOGDEBUG):
    xbmc.log("[Pneuma] " + message, level)


# Set from pressing Play until the first frame, to the time it was set. The skin shows its black
# loading screen while this holds, and the service clears it.
LOADING = "Pneuma.Player.Loading"


STARTING = "Window.IsActive(busydialog) | Window.IsActive(busydialognocancel)"


def start(path):
    """Plays a path. Pneuma's own buttons choose Resume or start over, and JellyCon seeks to match,
    so Kodi's own resume question is skipped."""
    # Kodi exits if a second title starts while it is still opening the first: its busy dialog can't
    # show twice. A title that is opening is left to finish.
    if xbmc.getCondVisibility(STARTING):
        return
    HOME.setProperty(LOADING, str(time.time()))
    query = dict(urllib.parse.parse_qsl(path.partition("?")[2]))
    if "audio_stream_index" in query:
        HOME.setProperty(TRACKS, "{}:{},{}".format(query.get("item_id", ""), query["audio_stream_index"], query["subtitle_stream_index"]))
    else:
        HOME.clearProperty(TRACKS)
    xbmc.executebuiltin("PlayMedia({},noresume)".format(path))
