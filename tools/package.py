#!/usr/bin/env python3
"""Builds Pneuma's Kodi repository into dist/repo, as kodi.siphonophore.org/repo serves it.

    dist/repo/
        index.html                          the page Kodi's file browser reads: one link, the zip below
        repository.siphonophore.zip         the repository add-on, under a name that never changes
        addons.xml, addons.xml.md5          what Kodi reads to find add-ons and their updates
        <id>/<id>-<version>.zip             each add-on
        <id>/resources/...                  each add-on's icon and fanart, shown while browsing

Kodi updates an add-on when addons.xml lists a higher version than the one installed, so a release
is a version raise in addon.xml and a publish of this folder.
"""
import argparse
import hashlib
import os
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDONS = ["repository.siphonophore", "script.pneuma.helper", "skin.pneuma"]
OUT = os.path.join(ROOT, "dist", "repo")
SKIP_DIRS = {"__pycache__"}
SKIP_FILES = {".DS_Store"}
STABLE_ZIP = "repository.siphonophore.zip"
PUBLISHED = "https://kodi.siphonophore.org/repo/"


def read_addon(addon, url):
    path = os.path.join(ROOT, addon, "addon.xml")
    with open(path, encoding="utf-8") as handle:
        text = handle.read().replace(PUBLISHED, url)
    return ET.fromstring(text.encode("utf-8")), text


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
                    archive.writestr(inside, text)
                else:
                    archive.write(full, inside)
    return target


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
    url = parser.parse_args().url
    if not url.endswith("/"):
        url += "/"
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    entries = []
    for addon in ADDONS:
        root, text = read_addon(addon, url)
        if root.get("id") != addon:
            sys.exit("{}/addon.xml names {}".format(addon, root.get("id")))
        version = root.get("version")
        built = zip_addon(addon, version, text)
        copy_assets(addon, root)
        entries.append(addon_entry(text))
        print(os.path.relpath(built, ROOT))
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
