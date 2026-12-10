# Installation

This guide starts from a fresh Kodi 21 on Estuary, its default skin, and ends at Pneuma's sign-in. Kodi looks the same on every device, so the steps match on a TV box, a PC or an Xbox.

![A fresh Kodi](screenshots/setup/01-first-start.jpg)

The steps in order:

1. Allow add-ons from unknown sources.
2. Add the Jellyfin repository as a file source.
3. Install the Jellyfin repository.
4. Install JellyCon from it.
5. Install Pneuma's two zips.
6. Switch to Pneuma.

## Get Pneuma's Zips

Pneuma is two zip files, `script.pneuma.helper` and `skin.pneuma`. Pneuma isn't in a Kodi repository, so build the zips from the source with:

```bash
tools/package.sh
```

The zips land in `dist/`. Put them somewhere Kodi can read, such as a USB drive, a network share or the device's own storage.

## 1. Allow Unknown Sources

Kodi installs zip files only once unknown sources are allowed.

1. Open **Settings** (the gear), then **System**.
2. Pick **Add-ons** on the left.
3. Turn on **Unknown sources**.

![System → Add-ons](screenshots/setup/03-addons-settings.jpg)

Kodi warns that add-ons get access to your data. Pick **Yes**.

![The unknown sources warning](screenshots/setup/04-unknown-sources-warning.jpg)

## 2. Add the Jellyfin Source

JellyCon comes from the Jellyfin Kodi repository. Kodi reads the repository's zip from a file source.

1. Open **Settings**, then **File manager**.
2. Pick **Add source**.

    ![File manager](screenshots/setup/05-file-manager.jpg)

3. Pick `<None>` and type this address, then **OK**:

    ```
    https://kodi.jellyfin.org
    ```

    ![The address](screenshots/setup/07-source-address.jpg)

4. Under **Enter a name for this media source**, type `Jellyfin`, then pick **OK**.

    ![The named source](screenshots/setup/08-source-named.jpg)

## 3. Install the Jellyfin Repository

1. Open **Add-ons** from Kodi's home menu, then the box icon at the top left for the **Add-on browser**.

    ![The add-on browser](screenshots/setup/09-addon-browser.jpg)

2. Pick **Install from zip file**, then **Jellyfin**.
3. Pick `repository.jellyfin.kodi.zip`. Kodi shows **Add-on installed** in the corner.

    ![The Jellyfin source](screenshots/setup/11-jellyfin-repo-zip.jpg)

## 4. Install JellyCon

1. In the Add-on browser, pick **Install from repository**, then **Kodi Jellyfin Addons**.

    ![Repositories](screenshots/setup/12-repositories.jpg)

2. Pick **Video add-ons**, then **JellyCon**. Pick JellyCon, not Jellyfin: Jellyfin is a different add-on that syncs into Kodi's own library.

    ![Video add-ons](screenshots/setup/14-video-addons.jpg)

3. Pick **Install**. Kodi installs JellyCon and what it needs.

    ![JellyCon](screenshots/setup/15-jellycon-info.jpg)

4. JellyCon asks to look for a server once it starts. Pick **No**. Pneuma's sign-in sets JellyCon up for you.

    ![JellyCon's first question](screenshots/setup/17-after-jellycon.jpg)

## 5. Install Pneuma

Install the helper first, since the skin needs it.

1. In the Add-on browser, pick **Install from zip file**.
2. Go to where you put Pneuma's zips and pick `script.pneuma.helper`.
3. Pick **Install from zip file** again and pick `skin.pneuma`.

![Pneuma's zips](screenshots/setup/18-pneuma-zips.jpg)

Pneuma's helper waits quietly until Pneuma is Kodi's skin, so nothing of Pneuma's shows in Estuary.

## 6. Switch to Pneuma

Once the skin installs, Kodi offers to switch. Pick **Yes**.

![Switch to this skin](screenshots/setup/20-switch-skin-prompt.jpg)

Kodi reloads in Pneuma and asks to keep it. Pick **Yes** within a few seconds, or Kodi goes back to Estuary.

![Keep skin](screenshots/setup/21-keep-skin.jpg)

To switch later instead, open **Settings → Interface → Skin** and pick **Pneuma**.

Pneuma's sign-in opens next.

![Sign-in](screenshots/setup/22-sign-in.jpg)

Next: [Sign In](SignIn.md).
