"""Home's rows, top to bottom as a fresh install shows them: the one list the service, Settings, the row listings and the skin's
generated Includes_HomeRows.xml all read. After changing it, run dev/gen_home_rows.py.

No Kodi imports here, so the generator can read it outside Kodi.
Each row: key (also its setting, pneuma.hide_<key>, and count, Pneuma.Count.<key>), control id,
card shape (landscape, poster or square), string id for its header and setting, and the
Jellyfin item types it lists newest first, or None for a row with its own request.
"""

ROWS = [
    ("continue", 2101, "landscape", 32120, None),
    ("nextup", 2102, "landscape", 32121, None),
    ("movies", 2111, "poster", 32124, None),
    ("shows", 2112, "poster", 32125, None),
    ("music", 2113, "square", 32126, "MusicAlbum"),
    ("books", 2114, "poster", 32127, "Book,AudioBook"),
    ("collections", 2115, "poster", 32128, "BoxSet"),
    ("musicvideos", 2116, "poster", 32129, "MusicVideo"),
    ("homevideos", 2117, "poster", 32119, "Video"),
]

# Each card shape's row height, which the skin slides the rows by as focus passes them.
HEIGHTS = {"landscape": 410, "poster": 490, "square": 376}


def ordered(saved):
    """Home's rows in the viewer's order. Saved is the row keys as they were last arranged, and a
    row it doesn't name follows in the order above."""
    keys = [row[0] for row in ROWS]
    rank = {key: n for n, key in enumerate(key for key in saved if key in keys)}
    return sorted(ROWS, key=lambda row: (rank.get(row[0], len(rank)), keys.index(row[0])))
