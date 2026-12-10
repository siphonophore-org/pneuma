# Kodi for skin work: a virtual display shown in the browser through noVNC.
FROM debian:trixie-slim

ENV DEBIAN_FRONTEND=noninteractive \
    DISPLAY=:0 \
    HOME=/root \
    LIBGL_ALWAYS_SOFTWARE=1 \
    KODI_AE_SINK=NULL

RUN apt-get update && apt-get install -y --no-install-recommends \
        kodi kodi-repository-kodi kodi-eventclients-kodi-send \
        xvfb x11vnc novnc websockify \
        libgl1-mesa-dri mesa-utils \
        x11-apps imagemagick \
        curl ca-certificates unzip python3 procps \
        fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
COPY kodi.py /usr/local/bin/kodi.py
COPY pneuma.html /usr/share/novnc/pneuma.html
COPY userdata/ /opt/pneuma/userdata/
RUN chmod +x /usr/local/bin/entrypoint.sh /usr/local/bin/kodi.py

EXPOSE 8080 8085
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
