#!/usr/bin/env python3
"""Builds Pneuma's Kodi repository into dist/repo, as pneuma.siphonophore.org/repo serves it.

People add kodi.siphonophore.org as their source in Kodi. That address forwards to index.html and to
the repository zip here, and the installed repository then reads this folder directly.

    dist/repo/
        index.html                          the page Kodi's file browser reads: one link, the zip below
        repository.siphonophore.zip         the repository add-on, under a name that never changes
        addons.xml, addons.xml.md5          what Kodi reads to find add-ons and their updates
        <id>/<id>-<version>.zip             each add-on
        <id>/resources/...                  each add-on's icon and fanart, shown while browsing

Kodi updates an add-on when addons.xml lists a higher version than the one installed, so a release
is a version raise in addon.xml and a publish of this folder.

A published version never changes. With --keep, a version the published repository already holds is
copied from it as it is, so what a Kodi installed as 0.1.0 is what 0.1.0 stays, and work since then
waits for the next version. A zip built here holds the same bytes whenever it's built.
"""
import argparse
import hashlib
import io
import os
import shutil
import socket
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDONS = ["repository.siphonophore", "script.pneuma.helper", "skin.pneuma"]
OUT = os.path.join(ROOT, "dist", "repo")
SKIP_DIRS = {"__pycache__"}
SKIP_FILES = {".DS_Store"}
STABLE_ZIP = "repository.siphonophore.zip"
PUBLISHED = "https://pneuma.siphonophore.org/repo/"


def read_addon(addon, url):
    path = os.path.join(ROOT, addon, "addon.xml")
    with open(path, encoding="utf-8") as handle:
        text = handle.read().replace(PUBLISHED, url)
    return ET.fromstring(text.encode("utf-8")), text


def add(archive, inside, data):
    """Adds a file with a fixed date and mode, so the same files always make the same zip."""
    info = zipfile.ZipInfo(inside.replace(os.sep, "/"), date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    archive.writestr(info, data)


def zip_addon(addon, version, text):
    folder = os.path.join(OUT, addon)
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, "{}-{}.zip".format(addon, version))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for base, dirs, files in os.walk(os.path.join(ROOT, addon)):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if name in SKIP_FILES or name.endswith(".pyc"):
                    continue
                full = os.path.join(base, name)
                inside = os.path.relpath(full, ROOT)
                if inside == os.path.join(addon, "addon.xml"):
                    add(archive, inside, text.encode("utf-8"))
                else:
                    with open(full, "rb") as handle:
                        add(archive, inside, handle.read())
        # Every add-on carries the license it ships under.
        with open(os.path.join(ROOT, "LICENSE"), "rb") as handle:
            add(archive, os.path.join(addon, "LICENSE.txt"), handle.read())
    return target


def kept(keep, addon, version):
    """The published zip of this version and the addon.xml inside it, or None when the published
    repository doesn't hold the version yet."""
    name = "{0}/{0}-{1}.zip".format(addon, version)
    try:
        with urllib.request.urlopen(keep + name, timeout=30) as response:
            data = response.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise
    except urllib.error.URLError as error:
        # Before the first publish the address doesn't exist yet. Any other failure stops the
        # build, as building over a version that is published would change it.
        if isinstance(error.reason, socket.gaierror):
            return None
        raise
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        text = archive.read(addon + "/addon.xml").decode("utf-8")
    target = os.path.join(OUT, addon, "{}-{}.zip".format(addon, version))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "wb") as handle:
        handle.write(data)
    return target, text


def copy_assets(addon, root):
    """Kodi shows an add-on's icon and fanart from the repository before it installs."""
    for asset in root.iter("assets"):
        for child in asset:
            if not (child.text or "").strip():
                continue
            source = os.path.join(ROOT, addon, child.text.strip())
            target = os.path.join(OUT, addon, child.text.strip())
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(source, target)


def addon_entry(text):
    """The <addon> element as written, without the XML declaration."""
    start = text.index("<addon")
    return text[start:].strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=PUBLISHED,
                        help="where the repository is served, for a test server. Default: " + PUBLISHED)
    parser.add_argument("--keep", metavar="URL",
                        help="a published repository. Versions it already holds are copied from it, not built again")
    args = parser.parse_args()
    url = args.url if args.url.endswith("/") else args.url + "/"
    keep = args.keep and (args.keep if args.keep.endswith("/") else args.keep + "/")
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    entries = []
    for addon in ADDONS:
        root, text = read_addon(addon, url)
        if root.get("id") != addon:
            sys.exit("{}/addon.xml names {}".format(addon, root.get("id")))
        version = root.get("version")
        published = kept(keep, addon, version) if keep else None
        if published:
            built, text = published
        else:
            built = zip_addon(addon, version, text)
        copy_assets(addon, root)
        entries.append(addon_entry(text))
        print(os.path.relpath(built, ROOT) + (" (kept as published)" if published else ""))
        if addon == "repository.siphonophore":
            shutil.copyfile(built, os.path.join(OUT, STABLE_ZIP))
    index = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n{}\n</addons>\n'.format("\n".join(entries))
    ET.fromstring(index.encode("utf-8"))
    with open(os.path.join(OUT, "addons.xml"), "w", encoding="utf-8") as handle:
        handle.write(index)
    with open(os.path.join(OUT, "addons.xml.md5"), "w", encoding="utf-8") as handle:
        handle.write(hashlib.md5(index.encode("utf-8")).hexdigest())
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as handle:
        handle.write('<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>Siphonophore Kodi repository</title></head>\n'
                     '<body><a href="{0}">{0}</a></body></html>\n'.format(STABLE_ZIP))
    print(os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
