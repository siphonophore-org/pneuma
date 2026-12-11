# Installation

This guide starts from a fresh Kodi 21 on Estuary, its default skin, and ends at Pneuma's sign-in. Kodi looks the same on every device, so the steps match on a TV box, a PC or an Xbox.

![A fresh Kodi](screenshots/setup/01-first-start.jpg)

Pneuma installs from the Siphonophore Kodi repository, at the address `kodi.siphonophore.org`. The repository brings JellyCon along with Pneuma, and Kodi keeps all of them up to date from it.

The steps in order:

1. Allow add-ons from unknown sources.
2. Add the Siphonophore source.
3. Install the Siphonophore repository.
4. Install Pneuma from it.
5. Switch to Pneuma.

## 1. Allow Unknown Sources

Kodi installs a repository from a zip only once unknown sources are allowed.

1. Open **Settings** (the gear), then **System**.
2. Pick **Add-ons** on the left.
3. Turn on **Unknown sources**.

![System → Add-ons](screenshots/setup/03-addons-settings.jpg)

Kodi warns that add-ons get access to your data. Pick **Yes**.

![The unknown sources warning](screenshots/setup/04-unknown-sources-warning.jpg)

## 2. Add the Siphonophore Source

Kodi reads the repository's zip from a file source.

1. Open **Settings**, then **File manager**.
2. Pick **Add source**.

    ![File manager](screenshots/setup/05-file-manager.jpg)

3. Pick `<None>` and type this address, then **OK**:

    ```
    https://kodi.siphonophore.org
    ```

    ![The address](screenshots/setup/07-source-address.jpg)

4. Under **Enter a name for this media source**, type `Siphonophore`, then pick **OK**.

## 3. Install the Siphonophore Repository

1. Open **Add-ons** from Kodi's home menu, then the box icon at the top left for the **Add-on browser**.

    ![The add-on browser](screenshots/setup/09-addon-browser.jpg)

2. Pick **Install from zip file**, then **Siphonophore**.
3. Pick `repository.siphonophore.zip`. Kodi shows **Add-on installed** in the corner.

    ![The Siphonophore source](screenshots/setup/11-repository-zip.jpg)

## 4. Install Pneuma

1. In the Add-on browser, pick **Install from repository**, then **Siphonophore**.
2. Pick **Look and feel**, then **Skin**, then **Pneuma**.

    ![Pneuma in the repository](screenshots/setup/13-pneuma-info.jpg)

3. Pick **Install**. Kodi lists what Pneuma needs: **JellyCon**, which plays everything and keeps your sign-in, and **Pneuma Helper**. Pick **OK**.

    ![What installs with Pneuma](screenshots/setup/14-dependencies.jpg)

Kodi downloads all three, with JellyCon's own modules from Kodi's repository. If a download times out, pick **Install** again: Kodi keeps what it already has and fetches the rest.

Pneuma's helper waits quietly until Pneuma is Kodi's skin, so nothing of Pneuma's shows in Estuary. If JellyCon asks to look for a server, pick **No**. Pneuma's sign-in sets JellyCon up for you.

## 5. Switch to Pneuma

Once the skin installs, Kodi offers to switch. Pick **Yes**.

![Switch to this skin](screenshots/setup/20-switch-skin-prompt.jpg)

Kodi reloads in Pneuma and asks to keep it. Pick **Yes** within a few seconds, or Kodi goes back to Estuary.

![Keep skin](screenshots/setup/21-keep-skin.jpg)

To switch later instead, open **Settings → Interface → Skin** and pick **Pneuma**.

Pneuma's sign-in opens next.

![Sign-in](screenshots/setup/22-sign-in.jpg)

Next: [Sign In](SignIn.md).

## Updates

Pneuma updates itself. Kodi checks the Siphonophore repository about once a day and installs a newer Pneuma, Pneuma Helper or JellyCon when it finds one. When the skin updates while it's on screen, Kodi reloads it and you land back on Home, still signed in.

### Update at Once

1. Open **Settings → System → Kodi settings**, then **Add-ons** on the Home screen that opens.
2. Open the Add-on browser's side menu with Left and pick **Check for updates**.
3. Pick **Available updates**, then **Update all**.

Or open **My add-ons → Look and feel → Skin → Pneuma** and pick **Update**.

### See Which Version Is Installed

Open **My add-ons → Look and feel → Skin → Pneuma**. The version sits under the name. **Versions** lists the ones the repository holds.

### Choose How Kodi Updates

**Settings → System → Add-ons → Updates** has Kodi's choice. **Install updates automatically** is its default. **Notify, but don't install updates** leaves each update for you to start.

### When an Update Doesn't Arrive

* Pick **Check for updates**, as above. Kodi may not have looked yet today.
* Check **My add-ons → Add-on repository** lists **Siphonophore**, enabled. Pneuma installed from a zip file with no repository never updates.
* Check Pneuma's own page has **Auto-update** on.

## Already Using JellyCon

The Siphonophore repository reads the same Jellyfin repository as `repository.jellyfin.kodi`, so a JellyCon that's already installed, and its sign-in, stay as they are. Pneuma signs in with the server and user JellyCon already has.
