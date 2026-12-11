"""Tests of the helper's own logic: how it names things, what its rows list, where it seeks.

Run them with:  python3 -m unittest discover tests
"""
import unittest

import kodi  # noqa: F401  puts the stand-ins for Kodi's modules in place
from resources.lib import actions, items, player, rows, signin
from resources.lib.ui import HOME

TICKS = items.TICKS_PER_SECOND


class Naming(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(items.clock(0), "0:00")
        self.assertEqual(items.clock(75 * TICKS), "1:15")
        self.assertEqual(items.clock(3870 * TICKS), "1:04:30")

    def test_media_size(self):
        self.assertEqual(items.media_size({"Size": 8.2e9, "Bitrate": 9.1e6}), "8.2 GB  ·  9.1 Mbps")
        self.assertEqual(items.media_size({"Size": 3.5e8}), "350 MB")
        self.assertEqual(items.media_size({}), "")

    def test_video_lines(self):
        first, second = items.video_lines({"Codec": "hevc", "Width": 3840, "Height": 2160, "VideoRangeType": "DOVIWithHDR10",
                                           "RealFrameRate": 23.976, "BitRate": 5.8e7, "BitDepth": 10})
        self.assertEqual(first, "4K  ·  HEVC  ·  Dolby Vision")
        self.assertEqual(second, "23.976 fps  ·  58.0 Mbps  ·  10-bit")
        self.assertEqual(items.video_lines({"Codec": "h264", "Width": 1280, "Height": 720})[0], "720p  ·  H.264")

    def test_audio_and_subtitles(self):
        self.assertEqual(items.audio_lines({"Codec": "truehd", "Language": "eng", "ChannelLayout": "7.1"})[0],
                         "English  ·  Dolby TrueHD  ·  7.1")
        self.assertEqual(items.audio_lines({"Codec": "aac", "Language": "eng", "ChannelLayout": "stereo"})[0],
                         "English  ·  AAC  ·  Stereo")
        self.assertEqual(items.subtitle_name({"Codec": "subrip", "Language": "eng"}), "English SRT")
        self.assertEqual(items.subtitle_name({"Codec": "pgssub"}), "Unknown PGS")

    def test_track_names_put_what_differs_first(self):
        label = player._server_label({"Type": "Audio", "Codec": "ac3", "Language": "eng", "Channels": 2,
                                      "Title": "Commentary by the director"})
        self.assertEqual(label, "English  ·  Commentary  ·  Dolby Digital  ·  Stereo")
        label = player._server_label({"Type": "Subtitle", "Codec": "pgssub", "Language": "eng", "IsHearingImpaired": True,
                                      "IsForced": True})
        self.assertEqual(label, "English  ·  SDH  ·  Forced  ·  PGS")

    def test_button_labels_name_the_kind(self):
        self.assertEqual(items.played_label("Series", False), "Mark show as watched")
        self.assertEqual(items.favorite_label("BoxSet", False), "Mark collection as favorite")
        self.assertEqual(items.favorite_label("Person", True), "Remove person from favorites")


class Chapters(unittest.TestCase):
    STARTS = [0.0, 300.0, 600.0, 900.0]

    def test_next(self):
        self.assertEqual(player.chapter_target(self.STARTS, 10, 1), 300.0)
        self.assertEqual(player.chapter_target(self.STARTS, 299.5, 1), 600.0)
        self.assertIsNone(player.chapter_target(self.STARTS, 950, 1))

    def test_previous(self):
        # Well into a chapter, Previous restarts it. Just into one, it goes to the one before.
        self.assertEqual(player.chapter_target(self.STARTS, 450, -1), 300.0)
        self.assertEqual(player.chapter_target(self.STARTS, 301, -1), 0.0)
        self.assertEqual(player.chapter_target(self.STARTS, 1, -1), 0.0)


class Thumbnails(unittest.TestCase):
    def thumbs(self):
        thumbs = player.Thumbnails()
        thumbs.info = {"Interval": 10000, "ThumbnailCount": 250, "TileWidth": 10, "TileHeight": 10}
        return thumbs

    def test_which_picture(self):
        thumbs = self.thumbs()
        self.assertTrue(thumbs.due(125))
        self.assertEqual(thumbs.wanted, 12)
        thumbs.shown = 12
        self.assertFalse(thumbs.due(129))
        self.assertTrue(thumbs.due(130))

    def test_stops_at_the_last_picture(self):
        thumbs = self.thumbs()
        thumbs.due(99999)
        self.assertEqual(thumbs.wanted, 249)

    def test_no_thumbnails_no_work(self):
        self.assertFalse(player.Thumbnails().due(60))


class Api:
    """A server that knows one title."""

    def __init__(self, item):
        self.it = item

    def item(self, _):
        return self.it

    def image(self, *args, **kwargs):
        return "image"


class Rows(unittest.TestCase):
    SOURCES = [
        {"Id": "a", "Name": "1080p", "Container": "mkv", "Size": 8.2e9, "MediaStreams": [
            {"Type": "Video", "Codec": "h264", "Width": 1920, "Height": 1080},
            {"Type": "Audio", "Codec": "ac3", "Language": "eng", "ChannelLayout": "5.1"},
            {"Type": "Subtitle", "Codec": "subrip", "Language": "eng"},
            {"Type": "Subtitle", "Codec": "subrip", "Language": "eng"}]},
        {"Id": "b", "Name": "4K", "Container": "mkv", "MediaStreams": [
            {"Type": "Video", "Codec": "hevc", "Width": 3840, "Height": 2160}]},
    ]

    def cards(self, version, sources=None):
        api = Api({"Id": "x", "MediaSources": self.SOURCES if sources is None else sources})
        return [(li.getLabel(), li.getProperty("pneuma.detail"), li.getProperty("pneuma.on"))
                for _, li, _ in rows._media(api, {"id": "x", "version": version})]

    def test_versions_come_first_and_the_first_is_chosen(self):
        cards = self.cards("")
        self.assertEqual([c[0] for c in cards], ["Version", "Version", "Video", "Audio", "Subtitles", "File"])
        self.assertEqual([c[2] for c in cards[:2]], ["true", ""])
        self.assertEqual(cards[4][1], "English SRT")  # the same subtitle twice is named once

    def test_cards_follow_the_chosen_version(self):
        cards = self.cards("b")
        self.assertEqual([c[2] for c in cards[:2]], ["", "true"])
        self.assertIn("4K", cards[2][1])
        self.assertEqual([c[0] for c in cards], ["Version", "Version", "Video", "File"])

    def test_one_version_has_no_version_cards(self):
        self.assertNotIn("Version", [c[0] for c in self.cards("", self.SOURCES[:1])])
        self.assertEqual(self.cards("", []), [])

    PEOPLE = [{"Id": "1", "Name": "Lead", "Type": "Actor", "Role": "Hero"},
              {"Id": "1", "Name": "Lead", "Type": "Writer"},
              {"Id": "2", "Name": "Guest", "Type": "GuestStar", "Role": "Visitor"},
              {"Id": "3", "Name": "Boss", "Type": "Director"}]

    def names(self, part):
        api = Api({"Id": "x", "People": self.PEOPLE})
        return [(li.getLabel(), li.getLabel2()) for _, li, _ in rows._cast(api, {"id": "x", "part": part})]

    def test_cast_merges_a_persons_roles_and_leaves_out_guests(self):
        self.assertEqual(self.names("main"), [("Lead", "Hero, Writer"), ("Boss", "Director")])

    def test_guest_stars_have_their_own_row(self):
        self.assertEqual(self.names("guests"), [("Guest", "Visitor")])

    def test_tags(self):
        api = Api({"Id": "x", "GenreItems": [{"Id": "g", "Name": "Comedy"}], "Studios": [{"Id": "s", "Name": "Pixar"}],
                   "People": self.PEOPLE})
        found = [(li.getLabel(), li.getLabel2(), li.getProperty("pneuma.type")) for _, li, _ in rows._tags(api, {"id": "x"})]
        self.assertEqual(found, [("Comedy", "Genre", "Genre"), ("Pixar", "Studio", "Studio"), ("Boss", "Director", "Person")])

    def test_chapters_need_pictures(self):
        chapters = [{"Name": "One", "StartPositionTicks": 0, "ImageTag": "t"}, {"StartPositionTicks": 300 * TICKS, "ImageTag": "t"}]
        listed = [(li.getLabel(), li.getProperty("pneuma.ticks")) for _, li, _ in rows._chapters(Api({"Id": "x", "Chapters": chapters}), {"id": "x"})]
        self.assertEqual(listed, [("One", "0"), ("Chapter 2", str(300 * TICKS))])
        bare = [{"StartPositionTicks": 0}, {"StartPositionTicks": 5}]
        self.assertEqual(list(rows._chapters(Api({"Id": "x", "Chapters": bare}), {"id": "x"})), [])


class ViewOptions(unittest.TestCase):
    def setUp(self):
        kodi.labels.clear()
        HOME.setProperty("Pneuma.Library.1.Id", "lib")
        HOME.setProperty("Pneuma.Library.1.Type", "movies")

    def test_nothing_saved_follows_settings(self):
        kodi.labels["Skin.String(pneuma.sort)"] = "added"
        self.assertEqual(actions.library_path(1), "plugin://script.pneuma.helper/?row=library&id=lib&type=movies&sort=added")
        self.assertEqual(HOME.getProperty("Pneuma.Library.1.Filtered"), "")

    def test_a_librarys_own_sort_and_filters(self):
        kodi.labels["Skin.String(pneuma.view.lib)"] = "rating|unwatched|1|Sci-Fi & Fantasy|1999"
        path = actions.library_path(1, "M")
        self.assertEqual(path, "plugin://script.pneuma.helper/?row=library&id=lib&type=movies&sort=rating"
                               "&show=unwatched&fav=1&genre=Sci-Fi%20%26%20Fantasy&year=1999&letter=M")
        self.assertEqual(HOME.getProperty("Pneuma.Library.1.Filtered"), "true")

    def test_a_sort_alone_is_not_a_filter(self):
        kodi.labels["Skin.String(pneuma.view.lib)"] = "name|||||"
        actions.library_path(1)
        self.assertEqual(HOME.getProperty("Pneuma.Library.1.Filtered"), "")

    def test_a_folder_has_no_view_options(self):
        HOME.setProperty("Pneuma.Library.7.Id", "lib")
        HOME.setProperty("Pneuma.Library.7.Type", "folder")
        kodi.labels["Skin.String(pneuma.view.lib)"] = "rating|unwatched|||"
        self.assertNotIn("show=", actions.library_path(7))

    def test_summary(self):
        options = dict.fromkeys(actions.VIEW_KEYS, "")
        self.assertEqual(actions._filter_summary(options), "")
        options.update(show="unwatched", fav="1", genre="Comedy", year="2020")
        self.assertEqual(actions._filter_summary(options), "Unwatched  ·  Favorites  ·  Comedy  ·  2020")


class SignIn(unittest.TestCase):
    def test_a_bare_host_is_tried_secure_first(self):
        self.assertEqual(signin.candidates("jellyfin.example.com"),
                         ["https://jellyfin.example.com", "http://jellyfin.example.com"])

    def test_a_full_address_is_used_as_typed(self):
        self.assertEqual(signin.candidates("http://192.168.1.20:8096/"), ["http://192.168.1.20:8096"])
        self.assertEqual(signin.candidates("   "), [])


class DeviceId(unittest.TestCase):
    def test_the_user_part_is_made_as_jellycon_makes_it(self):
        # JellyCon: hashlib.md5(username.encode()).hexdigest()
        from resources.lib.source import device_suffix
        self.assertEqual(device_suffix("demo"), "fe01ce2a7fbac8fafaed7c982a04e229")


if __name__ == "__main__":
    unittest.main()


class Versions(unittest.TestCase):
    """Play starts the version picked on a title's page, with that version's own tracks."""

    ITEM = {"Id": "movie", "Type": "Movie", "UserData": {}, "MediaSources": [
        {"Id": "a", "DefaultAudioStreamIndex": 1, "MediaStreams": [{"Type": "Audio", "Index": 1}]},
        {"Id": "b", "DefaultAudioStreamIndex": 2, "DefaultSubtitleStreamIndex": 5,
         "MediaStreams": [{"Type": "Audio", "Index": 2}, {"Type": "Subtitle", "Index": 5}]}]}

    def play(self, version, shown="movie"):
        started = []
        HOME.clearProperty(actions.LOADING)
        HOME.setProperty("Pneuma.Details.Id", shown)
        HOME.setProperty("Pneuma.Details.Version", version)
        api, start = actions.Jellyfin, actions.start
        actions.Jellyfin = lambda: Api(self.ITEM)
        actions.start = started.append
        try:
            actions.play("movie", False)
        finally:
            actions.Jellyfin, actions.start = api, start
        return started[0]

    def test_no_pick_plays_the_first_version(self):
        path = self.play("")
        self.assertNotIn("media_source_id", path)
        self.assertIn("audio_stream_index=1&subtitle_stream_index=-1", path)

    def test_the_picked_version_and_its_tracks(self):
        path = self.play("b")
        self.assertIn("media_source_id=b", path)
        self.assertIn("audio_stream_index=2&subtitle_stream_index=5", path)

    def test_a_pick_on_another_titles_page_is_ignored(self):
        self.assertNotIn("media_source_id", self.play("b", shown="other"))
