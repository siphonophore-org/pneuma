# Branches

How work moves between `unstable` and `main`.

## The Two Branches

| Branch | Holds | Releases from it |
| :--- | :--- | :--- |
| `unstable` | Feature work, until it is tested in the dev Kodi. | Nothing |
| `main` | What is released, and patch fixes. | The docs at `pneuma.siphonophore.org`, and the Kodi repository that `kodi.siphonophore.org` forwards to |

No other branch lives on the remote. Work on `unstable` directly. A short branch for parallel work is fine, but merge it back and delete it the same day.

## Which Branch

* **Feature.** A new window, a new row, a helper action, or a change in how a screen behaves goes to `unstable`. It ships in a feature release, which raises the minor version.
* **Patch.** A fix for a released bug goes straight to `main`. It ships in a bug release, which raises the patch version.

## Both Add-ons Move Together

`skin.pneuma` and `script.pneuma.helper` share one version. A change to either raises both, and the skin's `<import>` of the helper names that version, so Kodi never pairs a skin with a helper it was not tested with.

## Sync and Promote

The **Sync Branches** workflow keeps the two in step, as it does in the other Siphonophore projects.

* **Sync** runs on every push to `main` and merges it into `unstable`, so a fix is never lost in the next feature release. A merge that conflicts opens a pull request from `sync/main-into-unstable` to resolve by hand.
* **Promote** is started by hand from the Actions tab for a release. It fast-forwards `main` to `unstable`, then starts the test, scan and publish runs on `main`.

Without the `SYNC_TOKEN` repository secret, both push with the workflow's own token and start the other workflows by hand. GitHub refuses that token a push that changes a workflow file, such as one of Renovate's action updates. `SYNC_TOKEN` lifts that: a fine-grained token for this repository with **Contents**, **Pull requests** and **Workflows** set to read and write. Its pushes start the other workflows themselves.

## Workflows

| Workflow | Runs on | Does |
| :--- | :--- | :--- |
| **Test Skin** | every push and pull request to either branch | XML parses, Python compiles, Home's generated rows are current, the helper's unit tests pass, strings are well formed, versions agree, the repository and the docs build. The helper also compiles and passes its tests on Python 3.8, the one Kodi 21 for Windows and Xbox brings before 21.3. |
| **Run CodeQL** | every push and pull request, and weekly | Scans the helper's Python. |
| **Publish Docs** | pushes to `main` | Builds the docs and the Kodi repository and publishes both to `pneuma.siphonophore.org`. |
| **Sync Branches** | pushes to `main`, and by hand | Sync and promote, above. |

Renovate opens one pull request against `unstable` for dependency updates.
