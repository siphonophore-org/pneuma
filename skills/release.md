# Release

How to cut a release of Pneuma.

## Versions

Both add-ons share one `MAJOR.MINOR.PATCH` version, starting at `0.1.0`.

| Part | Raise it when |
| :--- | :--- |
| `MAJOR` | Pneuma moves to a new Kodi major version |
| `MINOR` | The release adds or changes something a user will notice |
| `PATCH` | The release only fixes bugs |

## Before the Release

1. Read [review.md](review.md) against everything since the last release.
2. Retake the screenshots of every changed screen, per [documentation.md](documentation.md).
3. Raise the version in both `addon.xml` files, and the helper version the skin imports.
4. Add the release's lines to each add-on's `<news>`.

## Package

```bash
tools/package.sh
```

It zips both add-ons into `dist/`, ready for a Kodi repository or for **Install from zip file**.

## Checklist

* [ ] Both versions match, and the skin imports that helper version.
* [ ] The zips install cleanly in a fresh dev Kodi: `docker compose down -v`, then up.
* [ ] Screenshots, README, and guides match the release.
