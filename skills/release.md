# Release

How to cut a release of Pneuma.

## Versions

Both add-ons share one version.

The beta runs on `0.MINOR.PATCH`, starting at `0.1.0`. `MINOR` rises with something a user will notice, `PATCH` with bug fixes only.

The stable release and everything after it are numbered `KODI.JELLYFIN.PATCH`.

| Part | Is |
| :--- | :--- |
| `KODI` | The Kodi major version Pneuma is built for, such as `21` |
| `JELLYFIN` | The Jellyfin major version Pneuma is tested against, such as `12` |
| `PATCH` | Counts up with every release for that pair, starting at `1` |

The stable releases for Kodi 21 and Jellyfin 12 start at `21.12.1`, then `21.12.2`. `PATCH` goes back to `1` when either of the first two parts rises. Kodi installs the highest version it finds, so a higher part always wins: `21.13.0` over any `21.12.x`, and `22.12.0` over any `21.x`.

## Before the Release

1. Read [review.md](review.md) against everything since the last release.
2. Retake the screenshots of every changed screen, per [documentation.md](documentation.md).
3. Raise the version in both `addon.xml` files, and the helper version the skin imports.
4. Add the release's lines to each add-on's `<news>`.

## Publish

Pneuma ships through the Siphonophore Kodi repository, published beside the docs at `pneuma.siphonophore.org/repo/`. People type the short address `kodi.siphonophore.org` into Kodi. Two Cloudflare redirects make that work, as `repo.siphonophore.org` does for the Jellyfin plugins: `kodi.siphonophore.org/` forwards to `/repo/` (the page Kodi lists), and `kodi.siphonophore.org/repository.siphonophore.zip` forwards to that zip. Once installed, the repository reads `pneuma.siphonophore.org/repo/` itself. `tools/package.py` builds it into `dist/repo`, and the docs workflow builds and publishes it with the docs on every push to the default branch.

Kodi installs an update when `addons.xml` lists a higher version than the one installed. The workflow builds with `--keep`, so a version that is published stays as it was published, and work merged since reaches no one until the version is raised. A release is a version raise merged to the default branch: every Kodi with the repository picks it up on its next check, with nothing for the user to do.

`repository.siphonophore` has its own version. Raise it only when its `addon.xml` changes, such as a moved address. It reads Jellyfin's Kodi repository too, so JellyCon installs with Pneuma. When Jellyfin moves that repository, update its three addresses to match `repository.jellyfin.kodi`.

## Release

1. Raise the versions on `unstable` and let **Test Skin** pass.
2. Run **Sync Branches** with **promote** from the Actions tab. `main` moves to `unstable`, and **Publish Docs** publishes the docs and the repository.
3. Check `https://pneuma.siphonophore.org/repo/addons.xml` lists the new version.
4. Tag the commit `v` plus the version, such as `v0.1.0`, push the tag, and create the GitHub release from it with `skin.pneuma`'s zip, `script.pneuma.helper`'s zip and `repository.siphonophore.zip` from `dist/repo` attached. The notes say how to install, what the release does or changes, and what to know. A beta release, numbered `0.x`, is marked as a pre-release.

A published version is built again only when nobody has installed it, such as a first release that changed before it was announced: run **Publish Docs** by hand with **rebuild** ticked. A Kodi that has that version never sees the change.

## Checklist

* [ ] Both versions match, and the skin imports that helper version.
* [ ] `python3 tools/package.py` runs clean.
* [ ] Pneuma installs from the repository in a fresh Kodi container with nothing mounted, JellyCon and the helper with it, per [docs/Develop.md](../docs/Develop.md). The dev Kodi mounts both add-ons, so it can't show this.
* [ ] Screenshots, README, and guides match the release.
