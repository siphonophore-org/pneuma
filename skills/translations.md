# Translations

Every string Pneuma shows goes through Kodi's language files, so it can be translated.

## Where Strings Live

| Add-on | File |
| :--- | :--- |
| Skin | `skin.pneuma/language/resource.language.en_gb/strings.po` |
| Helper | `script.pneuma.helper/resources/language/resource.language.en_gb/strings.po` |

* The skin's own strings use ids 31000 to 31999, which Estuary leaves free. Use them as `$LOCALIZE[31xxx]`.
* The helper's strings use ids 32000 to 32999, through `xbmcaddon.Addon().getLocalizedString`.
* Use Kodi's core strings when one fits, such as 137 for Search.
* Logs stay in English.

## Fallbacks

The helper keeps an English copy of each of its strings in `items.FALLBACK`. Kodi loads an add-on's language file only when the add-on starts, so a string added during development reads empty until Kodi restarts. The fallback keeps a row from breaking in that gap. Add every new helper string to both places.
