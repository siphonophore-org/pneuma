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

    def test_order_and_the_later_filters(self):
        kodi.labels["Skin.String(pneuma.view.lib)"] = "runtime||||||desc|Holiday|Pixar|PG-13|4k"
        self.assertEqual(actions.library_path(1), "plugin://script.pneuma.helper/?row=library&id=lib&type=movies"
                                                  "&sort=runtime&order=desc&tag=Holiday&studio=Pixar&mpaa=PG-13&video=4k")
        self.assertEqual(HOME.getProperty("Pneuma.Library.1.Filtered"), "true")
        options = actions.view_options("lib")
        self.assertEqual([options[key] for key in ("tag", "studio", "mpaa", "video")], ["Holiday", "Pixar", "PG-13", "4k"])

    def test_an_order_alone_is_not_a_filter(self):
        kodi.labels["Skin.String(pneuma.view.lib)"] = "name||||||asc"
        actions.library_path(1)
        self.assertEqual(HOME.getProperty("Pneuma.Library.1.Filtered"), "")

    def test_a_sort_alone_is_not_a_filter(self):
        kodi.labels["Skin.String(pneuma.view.lib)"] = "name|||||"
        actions.library_path(1)
        self.assertEqual(HOME.getProperty("Pneuma.Library.1.Filtered"), "")

    def test_a_folder_has_no_view_options(self):
        HOME.setProperty("Pneuma.Library.7.Id", "lib")
        HOME.setProperty("Pneuma.Library.7.Type", "folder")
        kodi.labels["Skin.String(pneuma.view.lib)"] = "rating|unwatched|||"
        self.assertNotIn("show=", actions.library_path(7))

    def test_each_option_names_what_it_is_set_to(self):
        from resources.lib import view
        self.assertEqual(view.value_label("sort", ""), "Default")
        self.assertEqual(view.value_label("sort", "runtime"), "Runtime")
        self.assertEqual(view.value_label("order", "desc"), "Descending")
        self.assertEqual(view.value_label("fav", "1"), "Favorites")
        self.assertEqual(view.value_label("fav", "0"), "Non-favorites")
        self.assertEqual(view.value_label("fav", ""), "Everything")
        self.assertEqual(view.value_label("video", "4k"), "4K")
        self.assertEqual(view.value_label("genre", ""), "Any")
        self.assertEqual(view.value_label("genre", "Comedy"), "Comedy")

    def test_the_options_a_library_has(self):
        from resources.lib import view
        movies = [key for key, _ in view.options_for("movies")]
        self.assertEqual(movies, ["sort", "order", "show", "fav", "genre", "year", "tag", "studio", "mpaa", "video"])
        self.assertNotIn("video", [key for key, _ in view.options_for("tvshows")])
        self.assertEqual([key for key, _ in view.options_for("music")][2], "by")
        # Every option is one the library's saved view can hold, and one with a list of its own or the server's.
        for key in movies + ["by"]:
            self.assertIn(key, actions.VIEW_KEYS)
            self.assertTrue(view.fixed_choices(key) is not None or key in view.SERVER_LISTS, key)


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


class Review(unittest.TestCase):
    """What a review turned up, kept from coming back."""

    def setUp(self):
        del kodi.builtins[:]
        kodi.labels.clear()
        HOME.store.clear()

    def test_a_setting_changes_after_a_sign_in(self):
        from resources.lib import settings
        # The service marks a sign-in with the time, which is no whole number.
        HOME.setProperty(settings.REV, "1797097459.251287")
        kodi.labels["Container(6002).CurrentItem"] = "3"
        apply, settings._apply = settings._apply, lambda key: True
        try:
            settings.change("anything")
        finally:
            settings._apply = apply
        self.assertNotEqual(HOME.getProperty(settings.REV), "1797097459.251287")
        self.assertIn("SetFocus(6002,2,absolute)", kodi.builtins)

    def test_a_skin_string_keeps_its_commas(self):
        from resources.lib.ui import set_skin_string
        set_skin_string("pneuma.tab_order", "a,b,c")
        set_skin_string("pneuma.view.x", 'name||"Sci-Fi, Fantasy"')
        self.assertEqual(kodi.builtins, ['Skin.SetString(pneuma.tab_order,"a,b,c")',
                                         "Skin.SetString(pneuma.view.x,\"name||'Sci-Fi, Fantasy'\")"])

    def menu_for(self, kind):
        kodi.labels.update({"ListItem.Property(pneuma.id)": "x", "ListItem.Property(pneuma.type)": kind})
        offered = []
        dialog, kodi.sys.modules["xbmcgui"].Dialog = kodi.sys.modules["xbmcgui"].Dialog, lambda: kodi.types.SimpleNamespace(
            select=lambda heading, labels, **kwargs: offered.extend(labels) or -1)
        try:
            actions.menu()
        finally:
            kodi.sys.modules["xbmcgui"].Dialog = dialog
        return offered

    def test_only_titles_are_marked_from_the_menu(self):
        self.assertIn("Mark movie as watched", self.menu_for("Movie"))
        for kind in ("movies", "tvshows", "", "Chapter", "Version", "Genre", "Studio"):
            self.assertEqual(self.menu_for(kind), [], kind)
        self.assertEqual(self.menu_for("Person"), ["Mark person as favorite"])

    def test_a_trailer_id_is_only_what_youtube_makes(self):
        trailers = [{"Url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}, {"Url": "https://youtu.be/abc_DEF-123"},
                    {"Url": "https://www.youtube.com/watch?v=x),Quit("}, {"Url": "http://[x"}, {"Url": "https://vimeo.com/1"}]
        self.assertEqual([video for _, video in items.youtube_trailers({"RemoteTrailers": trailers})],
                         ["dQw4w9WgXcQ", "abc_DEF-123"])

    def test_runtime(self):
        self.assertEqual(items.runtime(125 * 60 * TICKS), "2h 5m")
        self.assertEqual(items.runtime(18 * 60 * TICKS), "18m")
        self.assertEqual(items.runtime(0), "")

    def test_the_version_playing_names_its_own_tracks(self):
        item = {"MediaSources": [{"Id": "a", "MediaStreams": [{"Type": "Audio", "Index": 1}]},
                                 {"Id": "b", "MediaStreams": [{"Type": "Audio", "Index": 4}]}]}
        HOME.setProperty(player.NOW_PLAYING, '{"item_id": "x", "source_id": "b"}')
        source, version = player._playing_source(item)
        self.assertEqual((source["Id"], version), ("b", "b"))
        HOME.setProperty(player.NOW_PLAYING, "null")
        self.assertEqual(player._playing_source(item)[1], "")

    def test_back_leaves_a_page_the_server_gave_no_answer_for(self):
        HOME.setProperty(actions.PAGES, "show|season")
        opened, actions.open_details = actions.open_details, lambda *args, **kwargs: False
        try:
            actions.page_back()
        finally:
            actions.open_details = opened
        self.assertEqual(HOME.getProperty(actions.PAGES), "show")


class Guide(unittest.TestCase):
    """Where the guide's focus lands and how far it scrolls."""

    def grid(self, programs):
        from resources.lib import guide

        class Quiet(guide.Grid):
            def _draw(self):
                pass

            def _light(self, on):
                pass

        grid = Quiet()
        grid._setup()
        grid.show_listing([{"id": "c", "name": "One", "number": "1", "logo": ""}],
                          {"c": [{"start": a * 60, "end": b * 60} for a, b in programs]})
        return grid

    def test_focus_passes_a_program_too_short_to_draw(self):
        grid = self.grid([(0, 60), (60, 65), (65, 120)])
        self.assertEqual(grid._near(0, 1), 2)
        self.assertEqual(grid._near(0, 1, step=-1), 0)
        self.assertEqual(grid._near(0, 0), 0)

    def test_a_channel_of_short_programs_keeps_its_place(self):
        grid = self.grid([(0, 5), (5, 10)])
        self.assertEqual(grid._near(0, 1), 1)

    def test_left_onto_a_program_long_over_shows_its_end(self):
        # The grid starts at 06:00. The program before ran from 00:00 to 03:00, three hours back,
        # which one step of 90 minutes doesn't reach.
        grid = self.grid([(0, 180), (400, 500)])
        grid.start, grid.index = 360 * 60, 1
        grid._move_to(0, 0)
        self.assertLessEqual(grid.start, (180 - 30) * 60)
        self.assertGreater(180 * 60, grid.start)


class Queue(unittest.TestCase):
    def setUp(self):
        HOME.store.clear()
        kodi.PlayList.paths[:] = []

    def test_only_what_pneuma_queued_counts(self):
        queue = kodi.PlayList()
        self.assertEqual(actions.queued(), 0)
        queue.paths[:] = ["a", "b"]
        # A title JellyCon played leaves its entry behind, which is no queue of Pneuma's.
        self.assertEqual(actions.queued(), 0)
        HOME.setProperty(actions.QUEUE, actions._queue_mark(queue))
        self.assertEqual(actions.queued(), 2)
        queue.paths[:] = ["c"]
        self.assertEqual(actions.queued(), 0)


class PlaybackInfo(unittest.TestCase):
    def test_a_conversion_says_why(self):
        session = {"TranscodingInfo": {"TranscodeReasons": ["VideoCodecNotSupported", "AudioCodecNotSupported", "SomethingElseEntirely"],
                                       "VideoCodec": "h264", "AudioCodec": "aac", "Bitrate": 8000000},
                   "NowPlayingItem": {"MediaStreams": [{"Type": "Video", "Codec": "hevc", "Width": 3840, "Height": 2160}]}}
        lines = player.info_lines({"playback_type": "Transcode"}, session)
        self.assertEqual(lines[0], "Playback: Transcode")
        self.assertEqual(lines[1], "Why: The video format isn't supported  ·  The audio format isn't supported  ·  Something else entirely")
        self.assertEqual(lines[2], "Video: 4K  ·  HEVC")
        self.assertEqual(lines[-1], "Sent as: H.264  ·  AAC  ·  8.0 Mbps")

    def test_direct_play_has_no_reason(self):
        self.assertEqual(player.info_lines({"playback_type": "DirectPlay"}, {}), ["Playback: Direct play"])


class TrackPicks(unittest.TestCase):
    ITEM = {"Id": "m", "MediaSources": [{"Id": "m", "DefaultAudioStreamIndex": 1, "MediaStreams": [
        {"Type": "Audio", "Index": 1, "Language": "eng", "Codec": "ac3", "Channels": 6},
        {"Type": "Audio", "Index": 2, "Language": "fre", "Codec": "aac", "Channels": 2},
        {"Type": "Subtitle", "Index": 3, "Language": "eng", "Codec": "subrip"}]}]}

    def setUp(self):
        HOME.store.clear()

    def test_the_buttons_name_what_play_starts_with(self):
        props = actions._track_props(self.ITEM, self.ITEM)
        self.assertEqual(props["Audio"], "true")
        self.assertEqual(props["AudioLabel"], "Audio: English  ·  Dolby Digital  ·  5.1")
        self.assertEqual(props["SubtitleLabel"], "Subtitles: Off")

    def test_a_pick_belongs_to_its_title(self):
        HOME.setProperty(actions.PICKED, "m::2,3")
        self.assertEqual(actions._picked("m"), (2, 3))
        self.assertIsNone(actions._picked("other"))
        self.assertEqual(actions._track_props(self.ITEM, self.ITEM)["SubtitleLabel"], "Subtitles: English  ·  SRT")

    def test_a_pick_holds_only_for_the_version_it_was_made_on(self):
        # Picked while the page showed version v2. The page is gone, so Play would start the first version.
        HOME.setProperty(actions.PICKED, "m:v2:5,6")
        self.assertIsNone(actions._picked("m"))
        HOME.setProperty(actions.PREFIX + "Id", "m")
        HOME.setProperty(actions.PREFIX + "Version", "v2")
        self.assertEqual(actions._picked("m"), (5, 6))

    def test_a_show_has_no_track_buttons(self):
        self.assertEqual(actions._track_props({"Id": "show"}, self.ITEM)["Audio"], "")


class Order(unittest.TestCase):
    def test_rows_follow_the_saved_order_and_the_rest_follow_them(self):
        from resources.lib import home_rows
        keys = [row[0] for row in home_rows.ordered(["shows", "gone", "continue"])]
        self.assertEqual(keys[:3], ["shows", "continue", "nextup"])
        self.assertEqual(len(keys), len(home_rows.ROWS))
        self.assertEqual([row[0] for row in home_rows.ordered([""])], [row[0] for row in home_rows.ROWS])

    def test_a_carried_row_lands_where_focus_does(self):
        from resources.lib import reorder
        self.assertEqual(reorder.carried(["a", "b", "c", "d"], 0, 2), ["b", "c", "a", "d"])
        self.assertEqual(reorder.carried(["a", "b", "c", "d"], 3, 0), ["d", "a", "b", "c"])


class SavedUsers(unittest.TestCase):
    def read(self, text):
        import io
        return signin.read_users(io.BytesIO(text.encode()))

    def test_only_a_list_of_users_counts(self):
        self.assertEqual(self.read('{"a": {"token": "t"}, "b": "not an entry"}'), {"a": {"token": "t"}})
        self.assertEqual(self.read("[]"), {})
        self.assertEqual(self.read("null"), {})
        self.assertEqual(self.read("not json"), {})


class LibraryQuery(unittest.TestCase):
    """What a library's filters ask the server for."""

    def ask(self, only):
        from resources.lib import jellyfin
        asked = {}
        api = jellyfin.Jellyfin.__new__(jellyfin.Jellyfin)
        api.source = kodi.types.SimpleNamespace(user_id="u")
        api.get = lambda path, query=None, **kwargs: asked.update(query) or {"Items": [{"Id": "a"}]}
        return asked, api.items("lib", only=only)

    def test_tag_studio_and_rating(self):
        asked, _ = self.ask({"tag": "Holiday", "studio": "Pixar", "mpaa": "PG-13"})
        self.assertEqual((asked["Tags"], asked["Studios"], asked["OfficialRatings"]), ("Holiday", "Pixar", "PG-13"))

    def test_video_kinds(self):
        self.assertEqual(self.ask({"video": "4k"})[0]["Is4K"], "true")
        asked, _ = self.ask({"video": "hd"})
        self.assertEqual((asked["IsHD"], asked["Is4K"]), ("true", "false"))
        self.assertEqual(self.ask({"video": "sd"})[0]["IsHD"], "false")

    def test_favorites_and_the_rest(self):
        self.assertEqual(self.ask({"fav": "1"})[0]["IsFavorite"], "true")
        self.assertEqual(self.ask({"fav": "0"})[0]["IsFavorite"], "false")
        self.assertNotIn("IsFavorite", self.ask({"fav": ""})[0])

    def test_every_filter_is_one_the_server_applies(self):
        # Nothing asks for a title's streams to sort through here.
        for only in ({"video": "4k"}, {"video": "hd"}, {"video": "sd"}, {"fav": "0"}, {"tag": "x"}):
            self.assertNotIn("MediaStreams", self.ask(only)[0]["Fields"])


class SleepTimer(unittest.TestCase):
    """The player's sleep timer: Kodi's own alarm, or the end of the title playing."""

    def setUp(self):
        HOME.store.clear()
        del kodi.builtins[:]
        self.stopped = []
        self.playing = player.NowPlaying()
        self.playing.player = kodi.types.SimpleNamespace(
            isPlayingVideo=lambda: self.video, stop=lambda: self.stopped.append(True), getTime=lambda: 0.0,
            getTotalTime=lambda: 0.0)
        self.video = True

    def now_playing(self, item_id):
        HOME.setProperty(player.NOW_PLAYING, '{"item_id": "%s"}' % item_id)

    def choose(self, position):
        dialog, kodi.sys.modules["xbmcgui"].Dialog = kodi.sys.modules["xbmcgui"].Dialog, lambda: kodi.types.SimpleNamespace(
            select=lambda heading, labels, **kwargs: position)
        try:
            player.choose_sleep()
        finally:
            kodi.sys.modules["xbmcgui"].Dialog = dialog

    def test_minutes_set_kodis_alarm(self):
        self.choose(2)
        self.assertEqual(kodi.builtins, ["CancelAlarm(pneuma.sleep,true)", "AlarmClock(pneuma.sleep,PlayerControl(Stop),30,silent)"])
        self.assertEqual(HOME.getProperty(player.SLEEP_AT_END), "")

    def test_off_cancels_both_kinds(self):
        HOME.setProperty(player.SLEEP_AT_END, "a")
        self.choose(0)
        self.assertEqual(kodi.builtins, ["CancelAlarm(pneuma.sleep,true)"])
        self.assertEqual(HOME.getProperty(player.SLEEP_AT_END), "")

    def test_the_end_of_the_title_names_the_title(self):
        self.now_playing("a")
        self.choose(len(player.SLEEP_MINUTES) + 1)
        self.assertEqual(HOME.getProperty(player.SLEEP_AT_END), "a")

    def test_the_title_it_waits_for_plays_on(self):
        self.now_playing("a")
        HOME.setProperty(player.SLEEP_AT_END, "a")
        self.playing.tick()
        self.assertEqual(self.stopped, [])
        self.assertEqual(HOME.getProperty(player.SLEEP_AT_END), "a")

    def test_the_title_after_it_is_stopped(self):
        self.now_playing("b")
        HOME.setProperty(player.SLEEP_AT_END, "a")
        self.assertFalse(self.playing.tick())
        self.assertEqual(self.stopped, [True])
        self.assertEqual(HOME.getProperty(player.SLEEP_AT_END), "")

    def test_set_before_the_title_was_known_it_takes_the_one_playing(self):
        self.now_playing("a")
        HOME.setProperty(player.SLEEP_AT_END, "true")
        self.playing.tick()
        self.assertEqual(self.stopped, [])
        self.assertEqual(HOME.getProperty(player.SLEEP_AT_END), "a")

    def test_it_lasts_through_the_gap_between_episodes_and_no_longer(self):
        self.video = False
        HOME.setProperty(player.SLEEP_AT_END, "a")
        self.playing.tick()
        self.assertEqual(HOME.getProperty(player.SLEEP_AT_END), "a")
        self.playing.idle_since -= player.SLEEP_GAP + 1
        self.playing.tick()
        self.assertEqual(HOME.getProperty(player.SLEEP_AT_END), "")


class QueueOrder(unittest.TestCase):
    """Add to queue joins at the end, and Play next leads."""

    def setUp(self):
        HOME.store.clear()
        kodi.PlayList.paths[:] = []
        xbmc = kodi.sys.modules["xbmc"]
        self.kept = (xbmc.executebuiltin, xbmc.executeJSONRPC, actions.Jellyfin)

        def builtin(command, wait=False):
            # JellyCon adds the entry it is asked for.
            if "action=add_to_playlist" in command:
                kodi.PlayList.paths.append(command.split("item_id=")[1].split("&")[0])

        def rpc(request):
            call = kodi.json.loads(request)
            if call["method"] == "Playlist.Swap":
                a, b = call["params"]["position1"], call["params"]["position2"]
                paths = kodi.PlayList.paths
                paths[a], paths[b] = paths[b], paths[a]
            return "{}"

        xbmc.executebuiltin, xbmc.executeJSONRPC = builtin, rpc
        actions.Jellyfin = lambda: kodi.types.SimpleNamespace(item=lambda item_id: {})

    def tearDown(self):
        xbmc = kodi.sys.modules["xbmc"]
        xbmc.executebuiltin, xbmc.executeJSONRPC, actions.Jellyfin = self.kept

    def test_add_joins_the_end_and_play_next_leads(self):
        actions.enqueue("a")
        actions.enqueue("b")
        actions.enqueue("c", first=True)
        self.assertEqual(kodi.PlayList.paths, ["c", "a", "b"])
        self.assertEqual(actions.queued(), 3)

    def test_what_a_title_left_behind_is_cleared_first(self):
        kodi.PlayList.paths[:] = ["left over"]
        actions.enqueue("a")
        self.assertEqual(kodi.PlayList.paths, ["a"])

    def test_an_entry_jellycon_never_made_adds_nothing(self):
        kodi.sys.modules["xbmc"].executebuiltin = lambda command, wait=False: None
        actions.enqueue("a")
        self.assertEqual(actions.queued(), 0)
        self.assertEqual(HOME.getProperty(actions.QUEUE), "")


class SignInSave(unittest.TestCase):
    """Saving a sign-in as JellyCon's own: the token first, then JellyCon's settings."""

    def setUp(self):
        import tempfile
        HOME.store.clear()
        self.folder = tempfile.mkdtemp()
        self.addon = kodi.Addon()
        self.kept = (signin.xbmcaddon.Addon, signin.xbmcvfs.translatePath, actions.refresh, signin.os.replace)
        signin.xbmcaddon.Addon = lambda addon_id="": self.addon
        signin.xbmcvfs.translatePath = lambda path: self.folder
        actions.refresh = lambda: None
        self.server = kodi.types.SimpleNamespace(address="https://example.test")

    def tearDown(self):
        import shutil
        signin.xbmcaddon.Addon, signin.xbmcvfs.translatePath, actions.refresh, signin.os.replace = self.kept
        shutil.rmtree(self.folder, ignore_errors=True)

    def saved(self):
        with open(kodi.os.path.join(self.folder, "auth.json"), encoding="utf-8") as handle:
            return kodi.json.load(handle)

    def test_a_sign_in_joins_the_ones_kept(self):
        signin.save(self.server, "ann", "1", "token-a")
        signin.save(self.server, "bo", "2", "token-b")
        self.assertEqual(self.saved(), {"ann": {"user_id": "1", "token": "token-a"}, "bo": {"user_id": "2", "token": "token-b"}})
        self.assertEqual(self.addon.getSetting("username"), "bo")
        self.assertEqual(self.addon.getSetting("server_address"), "https://example.test")
        self.assertEqual(kodi.os.listdir(self.folder), ["auth.json"])

    def test_a_save_that_fails_leaves_whoever_was_signed_in(self):
        signin.save(self.server, "ann", "1", "token-a")

        def full(source, target):
            raise OSError("no space left")

        signin.os.replace = full
        with self.assertRaises(OSError):
            signin.save(self.server, "bo", "2", "token-b")
        self.assertEqual(self.addon.getSetting("username"), "ann")
        self.assertEqual(self.saved(), {"ann": {"user_id": "1", "token": "token-a"}})
        self.assertEqual(kodi.os.listdir(self.folder), ["auth.json"])

    def test_a_file_that_holds_no_users_is_started_over(self):
        with open(kodi.os.path.join(self.folder, "auth.json"), "w", encoding="utf-8") as handle:
            handle.write("[]")
        signin.save(self.server, "ann", "1", "token-a")
        self.assertEqual(self.saved(), {"ann": {"user_id": "1", "token": "token-a"}})

    def test_forgetting_someone_else_keeps_the_sign_in(self):
        signin.save(self.server, "ann", "1", "token-a")
        signin.save(self.server, "bo", "2", "token-b")
        signin.forget("ann")
        self.assertEqual(list(self.saved()), ["bo"])
        self.assertEqual(self.addon.getSetting("username"), "bo")

class AirPlay(unittest.TestCase):
    """The AirPlay rows, against a stand-in for Kodi's own settings."""

    def setUp(self):
        import json
        import xbmc
        self.kodi = {"services.airplay": False, "services.zeroconf": False, "services.useairplaypassword": False}
        self.rpc = xbmc.executeJSONRPC

        def rpc(request):
            call = json.loads(request)
            setting = call["params"]["setting"]
            if setting not in self.kodi and setting != "services.airplaypassword":
                return json.dumps({"error": {"code": -32602}})
            if call["method"] == "Settings.SetSettingValue":
                self.kodi[setting] = call["params"]["value"]
                return json.dumps({"result": True})
            return json.dumps({"result": {"value": self.kodi[setting]}})

        xbmc.executeJSONRPC = rpc

    def tearDown(self):
        import xbmc
        xbmc.executeJSONRPC = self.rpc

    def keys(self):
        from resources.lib import settings
        return [row["key"] for row in settings.rows("system")]

    def test_on_turns_on_zeroconf_and_shows_the_password(self):
        from resources.lib import settings
        self.assertEqual(self.keys()[:2], ["airplay", "kodi"])
        self.assertTrue(settings._apply("airplay"))
        self.assertTrue(self.kodi["services.zeroconf"] and self.kodi["services.airplay"])
        self.assertEqual(self.keys()[:2], ["airplay", "airplaypassword"])
        self.assertTrue(settings._apply("airplay"))
        self.assertFalse(self.kodi["services.airplay"])

    def test_no_row_where_kodi_has_no_airplay(self):
        del self.kodi["services.airplay"]
        self.assertEqual(self.keys()[0], "kodi")


if __name__ == "__main__":
    unittest.main()
