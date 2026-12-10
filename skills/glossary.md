# Glossary

The agreed name for every concept in Pneuma. The skin, the docs, and the code use these words and no others.

| Term | Meaning | In Code | Not |
| :--- | :--- | :--- | :--- |
| Skin | `skin.pneuma`, the XML Kodi draws | `skin.pneuma` | Theme |
| Helper | `script.pneuma.helper`, which reads Jellyfin for the skin | `script.pneuma.helper` | Widget pack, backend |
| JellyCon | The Jellyfin add-on Pneuma signs in and plays through | `plugin.video.jellycon` | Jellyfin add-on |
| Home | The first window: tab bar, hero, and rows | `Home.xml` | Main menu |
| Tab bar | The pills across the top of Home | Control `9000` | Menu, nav |
| Hero | The large logo, facts, and plot above the home rows | `PneumaHero*` | Spotlight, banner |
| Row | A header and a horizontal list of cards | `Pneuma*Row` | Widget, shelf |
| Card | One item in a row: a poster, a 16:9 image, or a round photo | `Pneuma*Card` | Tile, thumb |
| Detail page | The page for one movie, show, or episode | `Custom_1150_Details.xml` | Info screen |
| Continue watching | The row of items started but not finished | `row=home&key=continue` | Resume, In progress |
| Next up | The next episode of each show being watched | `row=home&key=nextup` | Up next |
| Recently added | The newest items in one library | `row=home&key=movies` and the other keys in `home_rows.py` | Latest, New |
| Library | One Jellyfin library, shown as a tab | `Pneuma.Library.N` | View, collection |
| Refresh | Reloading lists after a change; each Home row has its own | `Pneuma.Refresh`, `Pneuma.Refresh.<key>` | Reload |
| Dev Kodi | The Kodi in Docker that Pneuma is built against | `dev/` | Test box |
