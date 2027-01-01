import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from meme import MemeGenerator, Template, clean_text, font_size_for, wrap_caption


class TemplateTests(unittest.TestCase):
    def test_builtin_templates_listed_sorted(self):
        names = [t.name for t in MemeGenerator().templates()]
        self.assertEqual(names, sorted(names))
        self.assertIn("midnight-thoughts", names)

    def test_filter_by_tag(self):
        found = MemeGenerator().templates(tag="gaming")
        self.assertEqual([t.name for t in found], ["neon-arcade"])

    def test_invalid_colour_rejected(self):
        with self.assertRaises(ValueError):
            Template("bad", "red", "#000000")

    def test_duplicate_template_rejected(self):
        generator = MemeGenerator()
        with self.assertRaises(ValueError):
            generator.add_template(Template("midnight-thoughts", "#000000", "#FFFFFF"))

    def test_seeded_random_template_is_stable(self):
        generator = MemeGenerator()
        self.assertEqual(generator.random_template(seed=7),
                         generator.random_template(seed=7))


class CaptionTests(unittest.TestCase):
    def test_wrap_uppercases_and_wraps(self):
        lines = wrap_caption("one more episode i said at midnight", width=12)
        self.assertTrue(all(line == line.upper() for line in lines))
        self.assertTrue(all(len(line) <= 12 for line in lines))

    def test_empty_caption_wraps_to_nothing(self):
        self.assertEqual(wrap_caption("   "), [])

    def test_longer_caption_gets_smaller_font(self):
        self.assertGreater(font_size_for(["SHORT"]),
                           font_size_for(["A MUCH LONGER CAPTION LINE HERE"]))


class MemeTests(unittest.TestCase):
    def setUp(self):
        self.generator = MemeGenerator()

    def test_create_and_caption(self):
        meme = self.generator.create("sunrise-win", "Top", "Bottom")
        self.assertEqual(meme.caption(), "Top / Bottom")
        self.assertEqual(meme.id, 1)

    def test_unknown_template_rejected(self):
        with self.assertRaises(KeyError):
            self.generator.create("nope", "Top")

    def test_empty_meme_rejected(self):
        with self.assertRaises(ValueError):
            self.generator.create("sunrise-win")

    def test_likes_drive_trending(self):
        first = self.generator.create("sunrise-win", "A")
        second = self.generator.create("forest-focus", "B")
        self.generator.like(second.id)
        self.generator.like(second.id)
        self.generator.like(first.id)
        self.assertEqual(self.generator.trending()[0].id, second.id)

    def test_like_unknown_meme_rejected(self):
        with self.assertRaises(KeyError):
            self.generator.like(999)

    def test_search_matches_caption_and_template(self):
        self.generator.create("neon-arcade", "Final boss energy")
        self.assertEqual(len(self.generator.search("boss")), 1)
        self.assertEqual(len(self.generator.search("arcade")), 1)
        self.assertEqual(self.generator.search("missing"), [])


class RenderTests(unittest.TestCase):
    def test_svg_contains_escaped_caption_and_colours(self):
        generator = MemeGenerator()
        meme = generator.create("midnight-thoughts", "Tom & Jerry <3", "Classic")
        svg = generator.render_svg(meme)
        self.assertIn("<svg", svg)
        self.assertIn("TOM &amp; JERRY &lt;3", svg)
        self.assertIn("#1B1F3B", svg)
        self.assertNotIn("<3", svg)

    def test_alt_and_share_text(self):
        generator = MemeGenerator()
        meme = generator.create("neon-arcade", "Final boss", "One HP left")
        self.assertIn("Top text: Final boss", generator.alt_text(meme))
        self.assertIn("#neonarcade", generator.share_text(meme))
        self.assertIn("<title>", generator.render_svg(meme))

    def test_control_characters_and_multiline_captions(self):
        generator = MemeGenerator()
        meme = generator.create("neon-arcade", "Line one\nline\x0btwo", "Done")
        svg = generator.render_svg(meme)
        self.assertNotIn("\x0b", svg)
        self.assertEqual(clean_text("a\x0bb  c"), "a b c")
        self.assertNotIn("\n", generator.share_text(meme))

    def test_round_trip_through_dict(self):
        generator = MemeGenerator()
        meme = generator.create("paper-note", "Revision time", "Chapter 4")
        generator.like(meme.id)
        restored = MemeGenerator.from_dict(generator.to_dict())
        self.assertEqual(restored.memes()[0].caption(), "Revision time / Chapter 4")
        self.assertEqual(restored.memes()[0].likes, 1)


if __name__ == "__main__":
    unittest.main()
