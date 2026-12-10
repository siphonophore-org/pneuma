# Logging

How the helper writes to Kodi's log. Kodi has no activity log, so the Siphonophore activity log rules have no counterpart here. The server log rules carry over to `kodi.log`.

## Levels

| Level | Use for |
| :--- | :--- |
| `LOGDEBUG` | A Jellyfin call that failed, a cache miss, a skipped row. Seen only with debug logging on. |
| `LOGINFO` | Never on a normal day. |
| `LOGWARNING` | JellyCon's saved sign-in can't be read, or a job on the service's worker thread failed. |
| `LOGERROR` | A plugin run that failed outright. |

## Messages

* Every line starts with `[Pneuma]`, through `source.log`.
* Say what failed and the path, such as `GET /Shows/NextUp failed: timed out`.
* Never log a token, a password, or a full URL with a token in it.
* Never log one line per item.

## Checklist

* [ ] A normal session writes nothing above debug.
* [ ] No line contains a token.
