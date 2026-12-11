# Documentation

How to write the README, screenshots, and release notes.

## The One Rule

Documentation describes the release it ships with. It reads as if this version were the only one that ever existed.

* Write what Pneuma does. Never write what it used to do, what it no longer does, or what it now does.
* History belongs in each add-on's `<news>` and the GitHub release notes.

## Images

The logo, the banner and every other brand image live in the `siphonophore` repository's `brand/pneuma/` folder, built by its `scripts/build_brand.py`. Pneuma links them by their raw address and keeps no copy. Screenshots stay here, under `docs/screenshots/`. An add-on's own `icon.png` and `fanart.jpg` stay in the add-on, as Kodi reads them from there.

The README follows the other Siphonophore projects: the banner, one paragraph, **What It Does**, **The Name**, **Documentation**, then credits and license.

## Writing Style

* Short sentences. One idea each.
* Title case headings in the README, the docs and the skills guides. Sentence case is for what's on screen.
* Name the on-screen label exactly, in bold: **Continue watching**, **Start over**.
* No em dashes. An en dash only in a numeric range.

## Screenshots

Screenshots come from the dev Kodi at 1920 by 1080, with `kodi.py shot`. Retake every screenshot that shows a changed screen before a release. Setup screenshots come from a clean Kodi container that installs from the published repository. Screenshots of Pneuma's own screens go under `docs/screenshots/pneuma/` and need a library with movies and shows. No screenshot shows a server name, a server address or a user name: skip sign-in's user step and the Account section, and paint over the two account lines in Settings' sidebar. Look at every image before it is committed.

## Every Change

Update the README and the guide that covers the area in the same commit as the change.

The MkDocs site in `docs/` is the user's guide: installation, sign-in, browsing, playback, every setting, and how Pneuma sits with Kodi. A change to a feature or setting updates its page there too. `mkdocs build --strict` must pass. Screenshots in `docs/` come from a fresh Kodi with no library, never from a real one.
