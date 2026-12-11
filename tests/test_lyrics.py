import unittest

from stoctave.lyrics import parse_lyrics


class LyricsTests(unittest.TestCase):
    def test_repeated_timestamps_and_offset(self):
        lyrics = "[ar:Artist]\n[offset:-100]\n[00:00.00]Intro\n[00:06][00:01.25]<00:01.25>Hello [again]"
        self.assertEqual(parse_lyrics(lyrics), [(0, "Intro"), (1150, "Hello [again]"), (5900, "Hello [again]")])

    def test_plain_lyrics_preserve_bracketed_section_titles(self):
        self.assertEqual(parse_lyrics("[Verse]\nA second line"), [(None, "[Verse]"), (None, "A second line")])
