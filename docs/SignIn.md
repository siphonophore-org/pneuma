# Sign In

Sign-in opens on its own the first time Pneuma starts, and whenever no one is signed in. It's Pneuma's own window, and it saves everything into JellyCon, so the two add-ons share one sign-in.

## Connect to Your Server

Type your server's address, such as `jellyfin.example.com` or `192.168.1.20:8096`, and pick **Connect**. Servers found on your network show under **Servers on your network**. Pick one to skip typing.

An address with no `http://` or `https://` in front is tried over https first, then http. If the server can't be reached, Pneuma says so and keeps the address so you can fix it.

A server with a self-signed certificate needs JellyCon's certificate check switched off first, under **Settings → System → More JellyCon settings**.

## Who's Watching

Pneuma shows the server's users, the same ones the Jellyfin login page shows, and anyone who has signed in on this Kodi before. Pick yourself, or **Someone else** to type a username.

Someone who has signed in here before switches back with no password, as JellyCon keeps their sign-in. That is JellyCon's **Persist user details** setting.

To take someone off this Kodi, hold Select on their card and confirm. Their session ends on the server, and they can sign in again with their password. A server can hide every user from its login page, and the people who have signed in here are then the only cards.

## Password or Quick Connect

Type the password and pick **Sign in**. To sign in without typing a password, pick **Quick Connect**. Pneuma shows a code: enter it in another Jellyfin app under **Quick Connect**, and Pneuma signs in once you approve it. Quick Connect needs to be on for the server, under **Dashboard → General** in Jellyfin.

Home fills with your rows as soon as you're in.

## The Signed-Out Screen

With no one signed in, Back from the server address closes sign-in, and Home shows **Welcome to Pneuma** with two buttons. **Sign in** opens sign-in again, and **Kodi settings** opens Kodi's own settings.

## Change Server or User

Open **Settings → Account**.

| Row | Does |
| :--- | :--- |
| **Server** | Opens sign-in at the server step, to sign in to another server. |
| **Signed in as** | Opens sign-in at **Who's watching?**, to switch user on this server. |
| **Device name** | The name this Kodi shows under in Jellyfin's dashboard. Starts as Kodi's own device name. |
| **Allow new accounts on this device** | On, **Who's watching?** offers **Someone else** and **Quick Connect**. Off, it lists only the people already signed in on this Kodi. |
| **Refresh from server** | Reads every row and page again from the server. |
| **Sign out** | Asks first, then ends this Kodi's session on the server and returns to the signed-out screen. |

## When the Server Ends Your Session

If the server turns the saved sign-in away, such as after the device is removed in Jellyfin's dashboard, Pneuma forgets it and opens sign-in again.
