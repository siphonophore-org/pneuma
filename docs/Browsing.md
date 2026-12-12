# Browsing

Pneuma moves like a remote: arrows move, Enter selects and Back goes back. On a keyboard, Backspace and Esc are both Back on Home. The context menu key opens the title menu.

## Tab Bar

The pills across the top: **Home**, a tab for each movie and show library, **Libraries**, **Search** and **Settings**. Library tabs and Live can be turned off or moved under [Settings → Libraries](Settings.md#libraries). The bar holds up to six of them, and the first six switched on show.

A tab shows once focus rests on it, so moving across the bar skips the tabs in between. Down or Select on a tab goes straight into it.

## Home

![Home, with the hero over the first row](screenshots/pneuma/home.jpg)

![Home's rows](screenshots/pneuma/rows.jpg)

Home is rows. A fresh install shows them in this order:

1. **Continue watching**
2. **Next up**
3. **Recently added movies**
4. **Recently added shows**, led by the show with the newest episode
5. **Recently added music**
6. **Recently added books**
7. **Recently added collections**
8. **Recently added music videos**
9. **Recently added home videos**

Each row has a switch under [Settings → Home](Settings.md#home), and **Change row order** there puts them in any order. A row shows only once it has titles, so the first row with titles is the top of Home.

Above the rows, the **hero** shows the focused title's backdrop, logo, facts and plot once focus rests on it. Its buttons match a title's page: **Play** or **Resume**, then start over, watched, favorite, shuffle and trailer. From the tab bar, the hero shows the title Down lands on. When that title is played or marked from the hero and its row moves on, such as **Next up** to the following episode, the hero and its buttons move on with it.

Past the first row, the focused row moves up under the tabs. Near a row's end, the row stops scrolling and focus moves right. Right from the last title loops back to the first.

Rows update on their own. When a title is watched, favorited or added, from Pneuma or any other Jellyfin app, only the rows it touches reload.

## Library Tabs

![A movie library](screenshots/pneuma/library.jpg)

A library tab is a grid of posters, or square cards for music and playlists. The letter bar on the right shows only titles starting with that letter, and picking the lit letter again shows everything. Up and Back from the grid always land on the tab. A spinner holds the screen while a tab loads.

### View Options

![View options](screenshots/pneuma/view.jpg)

The button at the top of the letter column sets how one library sorts and which of its titles show. Each library keeps its own choices.

The options are listed on the left, each with what it is set to. The choices of the option in focus are on the right, with a check on the one in use. Right or Enter moves into the choices, Enter picks one, and the library lists again behind the window. Back returns to the options, then closes the window.

| Option | Choices |
| :--- | :--- |
| **Sort by** | **Name**, **Date added**, **Release date**, **Rating**, **Critic rating**, **Runtime**, **Play count** or **Random**. **Default** follows [Settings → Libraries](Settings.md#libraries). |
| **Order** | **Ascending** or **Descending**. **Default** runs each sort its usual way: names from A, dates from the newest. |
| **List** | In a music library, **Albums** or **Artists**. Enter on an artist lists their albums. |
| **Watched** | **Everything**, **Unwatched** or **Watched**. |
| **Favorited** | **Everything**, **Favorites** or **Non-favorites**. |
| **Genre**, **Year**, **Tag**, **Studio**, **Parental rating** | **Any**, or one of the library's own. |
| **Video** | In a library of movies or videos: **Any**, **4K**, **HD** or **SD**. |

**Reset**, the red button at the bottom left, shows once something is set. It puts the library back as it opens: the Settings sort, every title and no letter. **Dismiss** closes the window.

Every filter is one the server applies, so a filtered library lists as fast as a whole one.

The button lights in the accent color while a filter is on. When the filters or the letter leave nothing to show, the grid says **No content** and offers **Reset**. A library with no titles at all says **No content** too, as does Home when it has no row to show.

Movie and show libraries get a tab by default, so the tab bar starts as **Home**, your movie and show libraries, **Libraries**, **Search** and **Settings**. Any other library, and Live, can join them under [Settings → Libraries](Settings.md#libraries).

## Libraries

Every library on the server. Each opens right there in a grid under its name, with the letter bar, and Back returns to Libraries. Collections, playlists and albums open in the same grid under their own name, with no letter bar, and Back goes up one level to the card they opened from. An album or a playlist lists one title to a line, with its number, who it's by and how long it runs. Tracks play. Books stay in the Jellyfin app. Live TV lists its channels with what each is showing, and a channel plays.

An album, collection or playlist card on Home or in search opens the same grid, and Back returns to the card it opened from.

## Live

When the server has Live TV, a **Live** tab can join the tab bar under [Settings → Libraries](Settings.md#libraries). It shows the guide: channels down the side and programs across a time line, with a line at the current time. Down moves into the guide, and Up from the first channel returns to the tab bar. The focused program's title, time, episode and overview sit above the grid. Enter on a program that's airing plays its channel. On a later program it says when the program starts.

## Search

![Suggestions](screenshots/pneuma/suggest.jpg)

![Search results](screenshots/pneuma/search.jpg)

A full-width field. Before anything is typed, **Suggestions** lists titles to try: favorites first, then a random pick of movies, shows and artists. The same list shows under **No results** when a search finds nothing. Results fill when typing pauses, in one row for each kind that has any: movies, shows, episodes, collections, people, albums, artists, tracks and channels. Down in the last row, the rows move up and the field fades, so the row clears the bottom of the screen.

## Detail Pages

![A movie's page](screenshots/pneuma/movie.jpg)

Enter on a title dims its card under a spinner and opens its page at once, with what the card already shows. The buttons follow a moment later. The page has the logo, facts (with the viewers' score and the critics' when the server has one) and plot, then **Play**, or **Resume** with the time left on the button, such as **Resume · 18m**. Round buttons follow for start over, watched, favorite, shuffle for shows, and the trailer, each named under the row as you focus it. A title that plays on its own, such as a movie or an episode, has an audio button when it has more than one audio track and a subtitles button when it has subtitles. Each names the track **Play** starts with, such as **Audio: English · AC3 · 5.1**, and Enter on one picks another. Seasons, episodes, cast and similar titles sit below. A show opens on the season and episode **Play** starts, and each person in the cast shows once with every role they play. Moving down into the rows fades the title block, darkens the backdrop and keeps the buttons at the top.

YouTube trailers need Kodi's YouTube add-on, which Kodi offers to install the first time.

Under the buttons, a page shows the rows it has something for:

| Row | Shows |
| :--- | :--- |
| **Chapters** | Each chapter with its picture and where it starts. Enter plays from there. |
| **Extras** | Special features, such as deleted scenes and interviews. Enter plays one. |
| **Movies** | On a collection's page, the movies in it. A collection opens as a page, with what it's about and its artwork. |
| **Cast and crew** | Enter on a person opens their page. |
| **Guest stars** | On an episode, the people in just that episode. |
| **More from** a collection | The other movies in the collection a movie belongs to. This goes by TMDb, so it shows for collections made from TMDb. |
| **More like this** | Similar titles. |
| **Genres, studios and directors** | Enter on a genre or a studio lists every movie and show with it. Enter on a director opens their page. |
| **Media details** | The video, audio and subtitle streams and the file. When a title has several versions, each has a card, and Enter on one makes **Play** start that version. |

### People

![A person's page](screenshots/pneuma/person.jpg)

A person's page has their picture, when and where they were born, what's written about them, and rows of the **Movies** and **Shows** on the server they're in. Enter on one opens its page, and Back returns to the person.

### Seasons and Episodes

![A show's seasons and episodes](screenshots/pneuma/show.jpg)

On a show's page, moving across the season pills changes the episodes below.

* Enter on a season opens the season's page. **Play** there starts the season's first unwatched episode, or its first episode once all are watched.
* Enter on an episode opens the episode's page.
* On either page, watched and favorite mark just that season or episode.
* Back returns to the page before, then to where the show was opened from.

## Title Menu

The context menu key on any Pneuma title, or holding Select on it, opens:

* **Play** or **Resume**
* **Mark show as watched** or **Mark show as unwatched**, naming the kind of title: movie, show, season or episode
* **Mark show as favorite** or **Remove show from favorites**, named the same way
* **Play trailer**
* **Shuffle show**, named the same way, for shows, seasons, albums and playlists
* **Play next**, once the queue holds something, which puts the title at its front
* **Add to queue**, for a movie, an episode, a video or a track
* **Play queue (3)**, with how many titles wait in it
* **Play on**, which lists the other devices ready to play and plays the title on the one picked
* **Add to playlist**, into one of your playlists or a playlist named there and then
* **Remove from playlist**, on a title inside a playlist
* **Go to** an album's or a track's artist, which lists the artist's albums

The three queue entries show while nothing is playing, as JellyCon stops what is playing to add to the queue. **Play** on a title starts that title alone and leaves the queue behind.

Everywhere else, the key opens Kodi's own context menu.

## Poster Marks

| Mark | Shows |
| :--- | :--- |
| Check | Watched |
| Number, or an accent corner | Unwatched episodes in a show or season, or an unwatched title |
| Heart | Favorite |
| Bar | How far into a partly watched title |

Each mark can be turned off under [Settings → Appearance](Settings.md#appearance).
