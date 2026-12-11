#!/bin/sh
# Starts the virtual display, the VNC bridge and Kodi, then sets Kodi up on first run.
set -e

KODI_HOME=/root/.kodi
mkdir -p "$KODI_HOME/userdata" "$KODI_HOME/addons"

# Seed the settings once. The volume keeps them after that.
if [ ! -f "$KODI_HOME/userdata/guisettings.xml" ]; then
    cp -n /opt/pneuma/userdata/* "$KODI_HOME/userdata/"
fi

# The Jellyfin Kodi repository, so JellyCon and its updates come from Jellyfin.
if [ ! -d "$KODI_HOME/addons/repository.jellyfin.kodi" ]; then
    curl -fsSL -o /tmp/repo.zip https://kodi.jellyfin.org/repository.jellyfin.kodi.zip \
        && unzip -q /tmp/repo.zip -d "$KODI_HOME/addons" \
        || echo "Could not fetch the Jellyfin Kodi repository"
fi

# A restarted container keeps the last display's lock, which stops Xvfb from starting.
rm -f /tmp/.X0-lock /tmp/.X11-unix/X0
Xvfb :0 -screen 0 1920x1080x24 -nolisten tcp &
sleep 1
# -repeat keeps key repeat on, so a held Enter reaches Kodi as a long press, which opens the context menu.
x11vnc -display :0 -forever -shared -nopw -quiet -repeat -rfbport 5900 &
websockify --web /usr/share/novnc 8080 localhost:5900 >/dev/null 2>&1 &

# Kodi restarts itself if it quits, so a skin crash or an Exit doesn't stop the container.
while true; do
    kodi --standalone --windowing=x11 -fs || true
    sleep 2
done
