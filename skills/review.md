# Review

The check to run on your own changes before you call them done.

## How to Review

1. Read the whole diff as a reviewer who did not write it: `git diff` and `git status`.
2. Go through each section below. Fix what fails, then read the diff again.
3. Run the checks and read their output. A check you did not run has not passed.

## Scope

* [ ] Every change serves the task. Nothing unrelated was reformatted or moved.
* [ ] No scratch files, screenshots outside `docs/`, or `__pycache__` are staged.

## Words

* [ ] Labels are sentence case and use the terms in [glossary.md](glossary.md).
* [ ] No em dashes. No "now", "no longer", or "new" in labels or docs.

## Skin

* [ ] `xmllint --noout` passes on every XML file touched.
* [ ] Every screen touched was seen in the dev Kodi, with a screenshot.
* [ ] Focus can reach every control with the arrow keys and leave it again.
* [ ] Back leaves every window.

## Helper

* [ ] `python3 -m py_compile` passes.
* [ ] A row with no sign-in, or with the server down, comes back empty with no error dialog.
* [ ] Only `signin.py` and `settings.py` write JellyCon's settings or `auth.json`.

## Inside Kodi

* [ ] A listing makes one Jellyfin call and ends with `endOfDirectory`.
* [ ] Images are asked for at card size.
* [ ] The service's loop calls no server. Server work is a job for its worker thread.

## Docs

* [ ] The README and the guides match the change.
