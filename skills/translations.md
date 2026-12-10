# Translations

Every string Pneuma shows goes through Kodi's language files, so it can be translated.

## Where Strings Live

| Add-on | File |
| :--- | :--- |
| Skin | `skin.pneuma/language/resource.language.en_gb/strings.po` |
| Helper | `script.pneuma.helper/resources/language/resource.language.en_gb/strings.po` |

* Estuary's strings sit at ids 31000 to 31611. Pneuma's own skin strings start at 31900. Use them as `$LOCALIZE[31xxx]`.
* The helper's strings use ids 32000 to 32999, through `xbmcaddon.Addon().getLocalizedString`.
* Use Kodi's core strings when one fits, such as 137 for Search.
* Logs stay in English.

## Fallbacks

Kodi loads an add-on's language file only when the add-on starts, so a string added during development reads empty until Kodi restarts. `items.text` falls back to the English in the helper's own `strings.po`, read straight from the file, so a new string shows in English straight away.
