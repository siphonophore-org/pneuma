"""Pneuma's sign-in: the server's address, then who's watching, then a password or Quick Connect.

The session is saved the way JellyCon saves its own (its settings, auth.json and device id), so
JellyCon plays with the same sign-in and the server sees one device.
"""
import http.client
import json
import os
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request
import uuid

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from .ui import HOME, focus, wait_for
from .items import text
from .source import device_suffix, header_value, log, ssl_context, verify_setting

JELLYCON = "plugin.video.jellycon"
ADDON_PATH = xbmcaddon.Addon("script.pneuma.helper").getAddonInfo("path")
# Sign-in waits less than JellyCon's request timeout, as someone is watching the screen.
TIMEOUT = 8
# What a request can fail with: no answer, an address that isn't one, or an answer that isn't Jellyfin's.
ERRORS = (urllib.error.URLError, ValueError, OSError, http.client.HTTPException)

# Window controls, matching PneumaSignIn.xml.
SERVER_EDIT, SERVER_CONNECT, SERVER_FOUND = 101, 102, 103
USERS = 201
PASSWORD_EDIT, PASSWORD_SIGNIN, PASSWORD_OTHER = 302, 303, 304
NAME_EDIT = 305
QUICK_CANCEL = 402
ACTION_BACK = (9, 10, 92)
# Holding Select, or the menu key.
ACTION_MENU = (117,)
# Settings → Account can keep this Kodi to the people already signed in on it.
LOCKED = "Skin.HasSetting(pneuma.lock_accounts)"


class Server:
    """One Jellyfin server, spoken to with JellyCon's client name and this device's id."""

    def __init__(self, address, device_id):
        self.address = normalize(address)
        self.device_id = device_id
        self.token = ""
        self.context = ssl_context(verify_setting())

    def _headers(self):
        auth = 'MediaBrowser Client="Kodi JellyCon", Device="{}", DeviceId="{}", Version="{}"'.format(
            header_value(device_name()), self.device_id, jellycon_version())
        if self.token:
            auth += ', Token="{}"'.format(self.token)
        return {"Authorization": auth, "Content-Type": "application/json", "Accept": "application/json"}

    def call(self, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.address + path, data=data, headers=self._headers(),
                                         method="POST" if data is not None else "GET")
        with urllib.request.urlopen(request, timeout=TIMEOUT, context=self.context) as response:
            raw = response.read()
        return json.loads(raw) if raw else {}

    def info(self):
        return self.call("/System/Info/Public")

    def users(self):
        try:
            return self.call("/Users/Public")
        except ERRORS:
            return []

    def avatar(self, user):
        tag = user.get("PrimaryImageTag")
        if tag:
            return "{}/Users/{}/Images/Primary?tag={}&maxWidth=300".format(self.address, user["Id"], tag)
        # A saved user the server doesn't list: its picture is asked for by id alone.
        return "{}/Users/{}/Images/Primary?maxWidth=300".format(self.address, user["Id"]) if user.get("saved") else ""


def normalize(address):
    """The address without trailing slashes and paths like /web."""
    address = address.strip().rstrip("/")
    for tail in ("/web/index.html", "/web"):
        if address.endswith(tail):
            address = address[:-len(tail)]
    return address.rstrip("/")


def candidates(address):
    """The addresses to try for what was typed. A bare host such as 192.168.1.20:8096 is tried
    over https first, then http, as most servers at home have no certificate."""
    address = normalize(address)
    if not address or "://" in address:
        return [address] if address else []
    return ["https://" + address, "http://" + address]


def device_name():
    """The name Jellyfin's dashboard shows for this device. JellyCon names every device "JellyCon", so
    that default becomes Kodi's own device name, set under Kodi's Services settings, and is saved."""
    try:
        addon = xbmcaddon.Addon(JELLYCON)
    except RuntimeError:
        return "Pneuma"
    name = addon.getSetting("deviceName")
    if name in ("", "JellyCon"):
        name = xbmc.getInfoLabel("System.FriendlyName") or "Kodi"
        addon.setSetting("deviceName", name)
    return name


def jellycon_version():
    try:
        return xbmcaddon.Addon(JELLYCON).getAddonInfo("version")
    except RuntimeError:
        return "0"


def client_id():
    """JellyCon's install id, created the way JellyCon creates it when missing."""
    path = xbmcvfs.translatePath("special://temp/jellycon_guid")
    handle = xbmcvfs.File(path)
    value = handle.read()
    handle.close()
    if not value:
        value = uuid.uuid4().hex
        handle = xbmcvfs.File(path, "w")
        handle.write(value)
        handle.close()
    return value


def device_id(user_name=""):
    """The id JellyCon sends for a user. Quick Connect starts before the user is known, as in JellyCon."""
    suffix = device_suffix(user_name) if user_name else uuid.uuid4().hex
    return "{}-{}".format(client_id(), suffix)


def read_users(handle):
    """The users in an open auth.json: name to entry. Anything else the file holds counts as no one."""
    try:
        users = json.load(handle)
    except ValueError:
        return {}
    if not isinstance(users, dict):
        return {}
    return {name: entry for name, entry in users.items() if isinstance(entry, dict)}


def write_users(path, users):
    """Saves auth.json whole: written beside itself, then swapped in, so a reader never sees half a file."""
    partial = path + ".pneuma"
    try:
        with open(partial, "w", encoding="utf-8") as handle:
            json.dump(users, handle, sort_keys=True, indent=4, ensure_ascii=False)
        os.replace(partial, path)
    except OSError:
        # Nothing half-written stays behind.
        try:
            os.remove(partial)
        except OSError:
            pass
        raise


def discover(wait=1.5):
    """Servers that answer Jellyfin's local network broadcast."""
    found = []
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(wait)
        sock.sendto(b"who is JellyfinServer?", ("255.255.255.255", 7359))
        while True:
            data, _ = sock.recvfrom(4096)
            try:
                server = json.loads(data.decode())
            except ValueError:  # something else answered on the port
                continue
            if isinstance(server, dict) and server.get("Address") and server["Address"] not in [s["Address"] for s in found]:
                found.append(server)
    except (OSError, ValueError):
        pass
    finally:
        sock.close()
    return found


def saved_users():
    """The users JellyCon has kept a sign-in for, as it lists them when it switches user: name to
    id and token. Empty when JellyCon's "Persist user details" is off."""
    try:
        addon = xbmcaddon.Addon(JELLYCON)
    except RuntimeError:
        return {}
    if addon.getSetting("save_user_to_settings") == "false":
        return {}
    try:
        with open(os.path.join(xbmcvfs.translatePath(addon.getAddonInfo("profile")), "auth.json"), "rb") as handle:
            return {name: entry for name, entry in read_users(handle).items() if entry.get("token")}
    except OSError:
        return {}


def save(server, user_name, user_id, token):
    """Saves the session as JellyCon's own, then tells Pneuma it's signed in."""
    addon = xbmcaddon.Addon(JELLYCON)
    profile = xbmcvfs.translatePath(addon.getAddonInfo("profile"))
    os.makedirs(profile, exist_ok=True)
    path = os.path.join(profile, "auth.json")
    try:
        with open(path, "rb") as handle:
            users = read_users(handle)
    except (OSError, ValueError):
        users = {}
    users[user_name] = {"user_id": user_id, "token": token}
    # The token is saved first. If it can't be, JellyCon's settings stay as they were, and whoever
    # was signed in still is.
    write_users(path, users)
    addon.setSetting("server_address", server.address)
    addon.setSetting("save_user_to_settings", "true")
    addon.setSetting("username", user_name)
    # JellyCon offers a speed test for a server it hasn't seen; this is its own mark for "skipped".
    addon.setSetting("server_speed_check_data", server.address + "-skipped")
    HOME.setProperty(JELLYCON + "-user_name", user_name)
    from . import actions
    actions.refresh()
    for n in range(1, 8):
        HOME.clearProperty("Pneuma.Grid.{}".format(n))
    HOME.setProperty("Pneuma.Tab", "home")
    xbmc.executebuiltin("NotifyAll(script.pneuma.helper,signedin)")


def forget(user_name):
    """Drops one user's kept sign-in. When it's the user signed in, Home goes back to signed out."""
    try:
        addon = xbmcaddon.Addon(JELLYCON)
    except RuntimeError:
        return
    path = os.path.join(xbmcvfs.translatePath(addon.getAddonInfo("profile")), "auth.json")
    try:
        with open(path, "rb") as handle:
            users = read_users(handle)
        users.pop(user_name, None)
        write_users(path, users)
    except (OSError, ValueError):
        pass
    current = HOME.getProperty(JELLYCON + "-user_name") or addon.getSetting("username")
    if current == user_name:
        addon.setSetting("username", "")
        HOME.clearProperty(JELLYCON + "-user_name")
        HOME.clearProperty("Pneuma.Ready")
        from . import actions
        actions.refresh()


def expired():
    """The server turned the saved sign-in away. One more request makes sure, then the dead token
    is forgotten and sign-in opens."""
    from .jellyfin import Jellyfin, UNAUTHORIZED
    HOME.clearProperty(UNAUTHORIZED)
    api = Jellyfin()
    if not api.ready:
        return
    try:
        api._request("GET", "/Users/Me")
    except urllib.error.HTTPError as error:
        if error.code == 401:
            sign_out(revoke=False)
    except ERRORS:
        pass


def sign_out(revoke=True):
    """Ends this user's session on the server, forgets the token here and in JellyCon, and opens sign-in."""
    try:
        addon = xbmcaddon.Addon(JELLYCON)
    except RuntimeError:
        return
    if revoke:
        from .jellyfin import Jellyfin
        Jellyfin().post("/Sessions/Logout")
    user_name = HOME.getProperty(JELLYCON + "-user_name") or addon.getSetting("username")
    path = os.path.join(xbmcvfs.translatePath(addon.getAddonInfo("profile")), "auth.json")
    try:
        with open(path, "rb") as handle:
            users = read_users(handle)
        users.pop(user_name, None)
        write_users(path, users)
    except (OSError, ValueError):
        pass
    addon.setSetting("username", "")
    HOME.clearProperty(JELLYCON + "-user_name")
    # Signed out at once, so Home shows its welcome screen without waiting for the service.
    HOME.clearProperty("Pneuma.Ready")
    from . import actions
    actions.refresh()
    start()


class SignIn(xbmcgui.WindowXMLDialog):
    """The sign-in screen. Its step property picks which part of PneumaSignIn.xml shows."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.change_server = False
        self.server = None
        self.found = []
        self.people = []
        self.kept = {}
        self.attempt = 0
        self.connecting = 0
        self.user = None
        self.quick = None
        self.done = False

    # Steps

    def step(self, name, focus):
        self.setProperty("step", name)
        self.setProperty("error", "")
        # The step's controls show once the skin sees the new step.
        wait_for("Control.IsVisible({})".format(focus), 0.5)
        self.setFocusId(focus)

    def onInit(self):
        address = ""
        try:
            address = xbmcaddon.Addon(JELLYCON).getSetting("server_address")
        except RuntimeError:
            pass
        self.getControl(SERVER_EDIT).setText(address)
        self.getControl(PASSWORD_EDIT).setType(xbmcgui.INPUT_TYPE_PASSWORD, text(32205))
        # The window shows its first step at once. Reaching the saved server happens beside it, so a
        # slow or sleeping server never leaves the window blank or deaf to Back.
        self.step("server", SERVER_EDIT)
        if address and not self.change_server:
            threading.Thread(target=self.connect, args=(address,), daemon=True).start()
        threading.Thread(target=self._discover, daemon=True).start()

    def _discover(self):
        self.found = discover()
        try:
            found = self.getControl(SERVER_FOUND)
            found.reset()
            for server in self.found:
                item = xbmcgui.ListItem(server.get("Name", ""), server["Address"])
                found.addItem(item)
            self.setProperty("found", "true" if self.found else "")
        except RuntimeError:  # sign-in closed before the search came back
            pass

    def connect(self, address):
        tries = candidates(address)
        if not tries:
            return
        self.setProperty("busy", "true")
        # The saved server is tried beside the window. An address picked since then is the one that counts.
        self.connecting += 1
        mine = self.connecting
        server = info = None
        for address in tries:
            try:
                server = Server(address, device_id())
                info = server.info()
                break
            except ERRORS:
                server = None
        if mine != self.connecting:
            return
        if not server:
            self.setProperty("busy", "")
            self.step("server", SERVER_EDIT)
            self.setProperty("error", text(32203))
            return
        self.getControl(SERVER_EDIT).setText(server.address)
        self.server = server
        self.setProperty("servername", info.get("ServerName", ""))
        self.setProperty("serveraddress", server.address)
        self.show_users()
        self.setProperty("busy", "")

    def show_users(self):
        """Lists who can sign in: the users the server shows on its login page, then any others
        JellyCon has kept a sign-in for, as JellyCon's own Change user does. A server can hide every
        user from its login page, and the kept ones are then the only cards."""
        self.people = self.server.users()
        self.kept = saved_users()
        listed = {person.get("Name") for person in self.people}
        for name, entry in sorted(self.kept.items()):
            if name not in listed:
                self.people.append({"Name": name, "Id": entry.get("user_id", ""), "saved": True})
        # With new accounts switched off, only people already signed in here show, and the two ways
        # to add someone are left out. With no one kept there'd be no way in, so everything shows.
        locked = bool(self.kept) and xbmc.getCondVisibility(LOCKED)
        if locked:
            self.people = [person for person in self.people if person.get("Name") in self.kept]
        users = self.getControl(USERS)
        users.reset()
        for person in self.people:
            item = xbmcgui.ListItem(person.get("Name", ""))
            item.setArt({"thumb": self.server.avatar(person)})
            item.setProperty("kind", "user")
            users.addItem(item)
        if not locked:
            other = xbmcgui.ListItem(text(32206))
            other.setProperty("kind", "other")
            users.addItem(other)
            quick = xbmcgui.ListItem(text(32207))
            quick.setProperty("kind", "quick")
            users.addItem(quick)
        self.setProperty("count", str(len(self.people) + (0 if locked else 2)))
        # Someone kept on this device can be removed from it by holding Select on them.
        self.setProperty("hint", text(32221) if self.kept else "")
        self.step("users", USERS)
        # The list opens on whoever is signed in.
        current = HOME.getProperty(JELLYCON + "-user_name")
        names = [person.get("Name") for person in self.people]
        if current in names:
            users.selectItem(names.index(current))

    def remove(self, person):
        """Takes someone off this device: asks first, ends their session on the server, and forgets
        their sign-in. Removing whoever is signed in signs them out."""
        name = person.get("Name", "")
        entry = self.kept.get(name)
        if not entry:
            return
        # The service closes JellyCon's own prompts while sign-in is open. This one is Pneuma's.
        HOME.setProperty("Pneuma.SignIn.Asking", "true")
        try:
            sure = xbmcgui.Dialog().yesno(name, text(32219) % name)
        finally:
            HOME.clearProperty("Pneuma.SignIn.Asking")
        if not sure:
            return
        self.setProperty("busy", "true")
        gone = Server(self.server.address, device_id(name))
        gone.token = entry["token"]
        try:
            gone.call("/Sessions/Logout", {})
        except ERRORS:
            pass  # the sign-in is forgotten here either way
        forget(name)
        self.setProperty("busy", "")
        self.show_users()

    def switch_to(self, person):
        """Signs in a user whose sign-in JellyCon kept, with no password. Returns False when the
        server no longer takes that sign-in, and the password is asked for."""
        name = person.get("Name", "")
        entry = self.kept.get(name) or {}
        if not entry.get("token"):
            return False
        self.setProperty("busy", "true")
        self.server.device_id = device_id(name)
        self.server.token = entry["token"]
        try:
            me = self.server.call("/Users/Me")
        except ERRORS:
            self.server.token = ""
            self.setProperty("busy", "")
            return False
        self.finish({"User": me, "AccessToken": entry["token"]})
        return True

    def ask_password(self, person):
        self.user = person
        self.getControl(PASSWORD_EDIT).setText("")
        self.getControl(NAME_EDIT).setText(person.get("Name", "") if person else "")
        self.setProperty("username", person.get("Name", "") if person else "")
        self.setProperty("avatar", self.server.avatar(person) if person else "")
        self.step("password", PASSWORD_EDIT if person else NAME_EDIT)

    def sign_in(self):
        name = self.user.get("Name", "") if self.user else self.getControl(NAME_EDIT).getText().strip()
        if not name:
            self.setFocusId(NAME_EDIT)
            return
        self.setProperty("busy", "true")
        self.server.device_id = device_id(name)
        try:
            auth = self.server.call("/Users/AuthenticateByName",
                                    {"Username": name, "Pw": self.getControl(PASSWORD_EDIT).getText()})
        except urllib.error.HTTPError:
            self.setProperty("busy", "")
            self.setProperty("error", text(32204))
            self.setFocusId(PASSWORD_EDIT)
            return
        except ERRORS:
            self.setProperty("busy", "")
            self.setProperty("error", text(32203))
            return
        self.finish(auth)

    def start_quick_connect(self):
        self.setProperty("busy", "true")
        try:
            self.server.device_id = device_id()
            self.quick = self.server.call("/QuickConnect/Initiate", {})
        except urllib.error.HTTPError as error:
            self.setProperty("busy", "")
            # The server answers 401 when Quick Connect is off. Anything else is the server failing.
            self.setProperty("error", text(32208 if error.code == 401 else 32203))
            return
        except ERRORS:
            self.setProperty("busy", "")
            self.setProperty("error", text(32203))
            return
        self.setProperty("busy", "")
        self.setProperty("code", " ".join(self.quick.get("Code", "")))
        self.step("quick", QUICK_CANCEL)
        # Each code has its own watcher. One left over from a cancelled code never signs anyone in.
        self.attempt += 1
        threading.Thread(target=self._wait_quick, args=(self.quick.get("Secret", ""), self.attempt), daemon=True).start()

    def _wait_quick(self, secret, attempt):
        """Watches one code. A failure here goes back to the users with an error, so the code
        never sits on screen after the watcher has stopped."""
        try:
            self._watch_quick(secret, attempt)
        except Exception as error:  # pylint: disable=broad-except
            log("Quick Connect stopped: {!r}".format(error), xbmc.LOGERROR)
            if attempt == self.attempt and not self.done:
                self.setProperty("busy", "")
                self.step("users", USERS)
                self.setProperty("error", text(32203))

    def _watch_quick(self, secret, attempt):
        monitor = xbmc.Monitor()
        for _ in range(300):
            if monitor.waitForAbort(2) or self.done or attempt != self.attempt or self.getProperty("step") != "quick":
                return
            try:
                state = self.server.call("/QuickConnect/Connect?secret=" + urllib.parse.quote(secret))
            except urllib.error.HTTPError as error:
                if error.code != 404:
                    continue
                # The server no longer knows the code: it ran out, or was turned down.
                if attempt == self.attempt and self.getProperty("step") == "quick":
                    self.step("users", USERS)
                    self.setProperty("error", text(32218))
                return
            except ERRORS:
                continue
            if attempt != self.attempt:
                return
            if state.get("Authenticated"):
                try:
                    auth = self.server.call("/Users/AuthenticateWithQuickConnect", {"Secret": secret})
                except ERRORS:
                    self.step("users", USERS)
                    self.setProperty("error", text(32203))
                    return
                if attempt == self.attempt and not self.done:
                    self.finish(auth)
                return

    def finish(self, auth):
        user = auth.get("User") or {}
        token = auth.get("AccessToken", "")
        if not token or not user.get("Id"):
            self.setProperty("busy", "")
            self.setProperty("error", text(32204))
            return
        try:
            save(self.server, user.get("Name", ""), user["Id"], token)
        except OSError as error:
            log("sign-in can't be saved: {}".format(error), xbmc.LOGERROR)
            self.setProperty("busy", "")
            self.setProperty("error", text(32350))
            return
        self.done = True
        self.close()

    # Input

    def onClick(self, control_id):
        if control_id in (SERVER_CONNECT, SERVER_EDIT):
            self.connect(self.getControl(SERVER_EDIT).getText())
        elif control_id == SERVER_FOUND:
            position = self.getControl(SERVER_FOUND).getSelectedPosition()
            if 0 <= position < len(self.found):
                self.getControl(SERVER_EDIT).setText(self.found[position]["Address"])
                self.connect(self.found[position]["Address"])
        elif control_id == USERS:
            item = self.getControl(USERS).getSelectedItem()
            kind = item.getProperty("kind")
            if kind == "quick":
                self.start_quick_connect()
            elif kind == "other":
                self.ask_password(None)
            else:
                person = self.people[self.getControl(USERS).getSelectedPosition()]
                if not self.switch_to(person):
                    self.ask_password(person)
        elif control_id in (PASSWORD_SIGNIN, PASSWORD_EDIT):
            self.sign_in()
        elif control_id == PASSWORD_OTHER:
            self.step("users", USERS)
        elif control_id == QUICK_CANCEL:
            self.attempt += 1
            self.step("users", USERS)

    def onAction(self, action):
        if action.getId() in ACTION_MENU and self.getProperty("step") == "users" and self.getFocusId() == USERS:
            position = self.getControl(USERS).getSelectedPosition()
            if 0 <= position < len(self.people):
                self.remove(self.people[position])
            return
        if action.getId() not in ACTION_BACK:
            return
        step = self.getProperty("step")
        if step in ("password", "quick"):
            self.attempt += 1
            self.step("users", USERS)
        elif step == "users":
            self.step("server", SERVER_EDIT)
        else:
            # Signed out, Home's welcome screen holds Sign in and Kodi settings.
            self.close()


def start(change_server=False):
    """Opens sign-in, unless it's already open."""
    if HOME.getProperty("Pneuma.SignIn.Open"):
        return
    before = (HOME.getProperty("Pneuma.Ready"), HOME.getProperty(JELLYCON + "-user_name"))
    HOME.setProperty("Pneuma.SignIn.Open", "true")
    try:
        window = SignIn("PneumaSignIn.xml", ADDON_PATH, "default", "1080i")
        window.change_server = change_server
        window.doModal()
        signed_in = window.done
    finally:
        HOME.clearProperty("Pneuma.SignIn.Open")
    # When who's signed in changed, the control that had focus may hide: the welcome screen's buttons
    # once signed in, Settings once signed out. Focus goes to the Home tab, or to Sign in.
    if before == (HOME.getProperty("Pneuma.Ready"), HOME.getProperty(JELLYCON + "-user_name")) and before[0]:
        return
    if not xbmc.getCondVisibility("Window.IsActive(home)"):
        return
    # Sign-in is still fading out when its script gets here, and while it is, Kodi sends SetFocus
    # to it and not to Home. Focus is set once it has gone.
    wait_for("!Window.IsVisible(PneumaSignIn.xml)", 2)
    # The service marks Home ready a moment after a sign-in. Backed out of, there's nothing to wait for.
    if HOME.getProperty("Pneuma.Ready") or (signed_in and wait_for("!String.IsEmpty(Window(Home).Property(Pneuma.Ready))", 5)):
        focus(9001, 5)
    else:
        focus(5001, 2)
