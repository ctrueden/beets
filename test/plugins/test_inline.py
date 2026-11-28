from typing import ClassVar

from beets import plugins
from beets.test.helper import PluginTestHelper
from beetsplug.inline import InlinePlugin


class TestInlineRecursion(PluginTestHelper):
    plugin: ClassVar[str] = "inline"

    def test_no_recursion_when_inline_shadows_fixed_field(self):
        self.config["item_fields"] = {
            "track_no": (
                "f'{disc:02d}-{track:02d}' if disctotal > 1 else f'{track:02d}'"
            )
        }

        plugins._instances.clear()
        plugins.load_plugins()

        item = self.add_item_fixture(
            artist="Artist",
            album="Album",
            title="Title",
            track=1,
            disc=1,
            disctotal=1,
        )

        out = item.evaluate_template("$track_no")

        assert out == "01"

    def test_inline_function_body_item_field(self):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "return track + 1", album=False, field_name="next_track"
        )

        item = self.add_item_fixture(track=3)
        assert func(item) == 4

    def test_inline_album_expression_uses_items(self):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "len(items)", album=True, field_name="item_count"
        )

        album = self.add_album_fixture()
        assert func(album) == len(list(album.items()))

    def test_inline_album_expression_uses_items_via_obj(self):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "len(db_obj.items())", album=True, field_name="item_count"
        )

        album = self.add_album_fixture()
        assert func(album) == len(list(album.items()))

    def test_inline_function_body_item_field_via_obj(self):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "return db_obj.track + 1", album=False, field_name="next_track"
        )

        item = self.add_item_fixture(track=3)
        assert func(item) == 4

    def test_inline_obj_missing(self):
        self.config["plugins"] = ["inline", "missing"]
        self.config["album_fields"] = {"has_missing": ("bool(db_obj.missing)")}

        plugins._instances.clear()
        plugins.load_plugins()

        album = self.add_album_fixture(track_count=1)
        album.tracktotal = 3
        for item in album.items():
            item.tracktotal = 3
            item.store()
        album.store()
        assert album._get("has_missing")

    def test_inline_function_body_obj(self):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "return db_obj.title", album=False, field_name="title_value"
        )

        item = self.add_item_fixture(track=3)
        assert func(item)

    def test_inline_album_field_skips_items_when_unused(self, monkeypatch):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "return album + '!'", album=True, field_name="loud_album"
        )
        album = self.add_album_fixture()

        def fail(*args, **kwargs):
            raise AssertionError("items should not be loaded")

        monkeypatch.setattr(type(album), "items", fail)
        assert func(album) == f"{album.album}!"

    def test_inline_field_used_in_nested_scope(self):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "def shout():\n    return title.upper()\nreturn shout()",
            album=False,
            field_name="loud_title",
        )

        item = self.add_item_fixture(title="Title")
        assert func(item) == "TITLE"

    def test_inline_expression_field_used_in_comprehension(self):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "''.join(c for c in title if c.isupper())",
            album=False,
            field_name="initials",
        )

        item = self.add_item_fixture(title="The Title")
        assert func(item) == "TT"

    def test_inline_dynamic_lookup_gets_all_fields(self):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "globals()['title']", album=False, field_name="title_value"
        )

        item = self.add_item_fixture(title="Title")
        assert func(item) == "Title"

    def test_inline_album_dynamic_lookup_gets_items(self):
        plugin = InlinePlugin()
        func = plugin.compile_inline(
            "len(globals()['items'])", album=True, field_name="item_count"
        )

        album = self.add_album_fixture()
        assert func(album) == len(list(album.items()))
