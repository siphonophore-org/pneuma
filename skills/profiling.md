# Profiling

How to find a slow screen in Pneuma. Profile only when there is a reason: a screen that is slow to fill, a stutter on focus, or a change to a row that every Home load runs.

## The Tiers

| Tier | Answers | Budget |
| :--- | :--- | :--- |
| 1. Time one row | Is one `?row=` run slow by itself | 10 minutes |
| 2. Time Home | Which row holds up Home | 30 minutes |
| 3. Skin rendering | Which control drops frames | Ask first |

## Tier 1

Time a row with the cache cleared:

```bash
docker exec pneuma-kodi-1 kodi.py builtin 'RunScript(script.pneuma.helper,action=refresh)'
```

Then load the row with `Files.GetDirectory` through `kodi.py rpc`, and time it. A row should fill in under a second on a local server. Most of that time is Jellyfin, so check the same call with `curl` before blaming Python.

## Tier 2

Turn on debug logging, open Home, and read the `[Pneuma]` lines and Kodi's `GetDirectory` times in `kodi.log`. The slowest row is the one to fix.

## Tier 3

The dev Kodi renders in software, so its frame rate says nothing about a real box. Check stutter on a real Kodi device before changing any animation.

## Common Fixes

* Ask for fewer `Fields`, or a smaller `Limit`.
* Ask for smaller images with `maxWidth`.
* Fold two calls in one row into one.
