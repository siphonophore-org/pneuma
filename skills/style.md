# Style

How Pneuma looks and reads. The target is the feel of a tvOS Jellyfin client: dark, calm, large art, and one obvious focus.

## Principles

1. **Art first.** A full-bleed backdrop behind every screen, a logo instead of a title when there is one.
2. **One focus, kept light.** The focused card gets a white ring that follows its corners. Buttons, tabs and rows turn white. Nothing grows, moves or fades on focus: Kodi redraws every frame of motion, and a slow box feels it. In card rows, focus stays on the first visible card and the row scrolls under it.
3. **Badges sit in the corner.** A poster's unwatched count, or a check once watched, is an accent tab flush with the card's top-right corner, with both rounded corners matching the card's 12 px radius. The tab is as wide as the count needs: one, two or three digits. An unwatched movie or episode gets an accent corner there instead. A favorite gets a red tab with a white heart flush with the top-left corner, and its button fills red, as the watched button fills with the accent, and a partly watched title an accent bar along the bottom. Each mark has its own switch under **Settings → Appearance**.
4. **Few words.** A row header is two or three words. A button is one or two.
5. **The same thing looks the same everywhere.** A movie poster is the same card on Home, in a library, and in search.

## Writing

* Sentence case for everything on screen: **Continue watching**, **Recently added movies**, **Start over**.
* Facts in one line, joined by a spaced middle dot: `2019  ·  PG-13  ·  2h 4m  ·  ★ 7.8`.
* No em dashes. An en dash only in a numeric range, such as `2015–2019`.
* Empty states say what to do: "Sign in to your Jellyfin server to start watching."

## Color

| Token | Use |
| :--- | :--- |
| `pneuma_text` | Titles and focused text |
| `pneuma_dim` | Body text, unfocused card titles |
| `pneuma_faint` | Subtitles and counts |
| `pneuma_ink` | Text on a focused pill |
| `$VAR[PneumaAccent]` | Progress, badges, and Estuary's focus color. Jellyfin purple by default, set live under **Settings → Appearance** |
| `pneuma_glass` / `pneuma_glass_focus` | Pills: idle and focused |
| `pneuma_card` | The placeholder behind a card before its art loads |

## Type

Noto Sans, from Estuary. Pneuma's fonts are the `pneuma_` set in `Font.xml`. Use them in Pneuma windows and nothing else.

## Shapes

| Piece | Size | Texture |
| :--- | :--- | :--- |
| Poster card | 228 by 342 | `pneuma/poster.png` mask |
| Landscape card | 420 by 236 | `pneuma/landscape.png` mask |
| Cast photo | 160 round | `pneuma/circle.png` mask |
| Button and tab | 76 and 64 high | `pneuma/pill.png`, border 30 |

The left edge of every Pneuma screen is 96 pixels in.

## Buttons in a Dialog

* A dialog's only button runs the full width of the dialog, across the bottom.
* A button sits at the trailing edge only when another button leads it: the leading one acts, the trailing one closes.
* A destructive action, such as **Reset**, is a button and never a row in the list. It leads, in red (`pneuma_destructive`): red text at rest, a red pill with white text in focus. Down from the list lands on the trailing button, never on the destructive one.
* A window whose choices take effect as they're made closes with **Dismiss**. A menu that can be backed out of closes with **Cancel**.
* An option with choices never opens a menu on top of a menu. The options sit on the left and the choices of the one in focus on the right, as in a library's view options.

## Kodi's Own Windows

Windows Pneuma didn't write keep Estuary's layout and take Pneuma's look from shared pieces, so a change to one of these reaches every window:

* `Defaults.xml`: a focused control is a white rounded box with dark text (`pneuma_glass_focus`, `pneuma_ink`). An idle one is glass.
* `Font.xml`: Estuary's font names keep their sizes and take Pneuma's weights.
* `Includes.xml`: `ColoredBackgroundImages` is the flat page, `TopBar` holds the title and the clock where Home has it, and `SettingsPanel` is the settings home's tiles.
* A focused row in a list is a glass bar (`pneuma_glass` on `lists/focus.png`) under white text. A focused button is white under dark text. An icon on a focused button is `pneuma_ink`.
* A switch is `pneuma/toggle-on.png` or `toggle-off.png`: a track with a hole for the knob, tinted the accent when on.
* Colors are named ones from `colors/defaults.xml`. No window writes a hex value.

## Motion

* Nothing zooms on focus. A focused card's picture shows at once, with no fade, as it is already loaded.
* Art fades in over 160 ms as it arrives.
* The detail page slides its rows up when they take focus.
* Backdrops fade over 400 ms.

## Checklist

* [ ] Sizes, colors, and fonts come from the tables above.
* [ ] Every Pneuma screen starts at x 96.
