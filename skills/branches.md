# Branches

How work moves between `unstable` and `main`.

## The Two Branches

| Branch | Holds | Releases from it |
| :--- | :--- | :--- |
| `unstable` | Feature work, until it is tested in the dev Kodi. | Nothing |
| `main` | What is released, and patch fixes. | The Siphonophore repository and the docs, at `kodi.siphonophore.org` |

No other branch lives on the remote. Work on `unstable` directly. A short branch for parallel work is fine, but merge it back and delete it the same day.

## Which Branch

* **Feature.** A new window, a new row, a helper action, or a change in how a screen behaves goes to `unstable`. It ships in a feature release, which raises the minor version.
* **Patch.** A fix for a released bug goes straight to `main`. It ships in a bug release, which raises the patch version.

## Both Add-ons Move Together

`skin.pneuma` and `script.pneuma.helper` share one version. A change to either raises both, and the skin's `<import>` of the helper names that version, so Kodi never pairs a skin with a helper it was not tested with.

## Sync

Merge `main` into `unstable` after every patch release, so a fix is never lost in the next feature release.
