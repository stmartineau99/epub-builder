import unittest

from english import Line, join_lines, parse_english

MARGIN = 500


def body(text, page=0, right=None):
    """A body line: 5 pt per character from x = 90, or ending at right."""
    return Line(text, 90, right if right is not None else 90 + 5 * len(text), page)


class TestJoinLines(unittest.TestCase):
    def test_full_line_continues(self):
        lines = [body("one two", right=MARGIN - 20), body("three.", right=200), body("four", right=MARGIN)]
        self.assertEqual(join_lines(lines), ["one two three.", "four"])

    def test_short_line_ends_paragraph(self):
        lines = [body("A short one."), body("Next paragraph.", right=MARGIN)]
        self.assertEqual(join_lines(lines), ["A short one.", "Next paragraph."])

    def test_speech_at_margin_ends_paragraph(self):
        lines = [body('"Why?"', right=MARGIN), body('"Because."', right=MARGIN)]
        self.assertEqual(join_lines(lines), ['"Why?"', '"Because."'])

    def test_hyphen_at_line_end_joins_without_space(self):
        lines = [body("I came from-", right=MARGIN), body("-said he.", right=MARGIN - 300), body("x", right=MARGIN)]
        self.assertEqual(join_lines(lines), ["I came from--said he.", "x"])

    def test_empty(self):
        self.assertEqual(join_lines([]), [])


class TestParseEnglish(unittest.TestCase):
    def test_chapters_without_front_matter_page_numbers_or_article(self):
        lines = [
            body("Front matter.", page=0), Line("1", 300, 305, 0),
            Line("2", 300, 305, 1), Line("1", 300, 305, 1), body("First.", page=1),
            body("Longer line", page=1, right=MARGIN),
            Line("3", 300, 305, 2), Line("2", 300, 305, 2), body("Second.", page=2),
            body("April 6, 2004", page=2), body("Article.", page=2),
        ]
        self.assertEqual(parse_english(lines), [(1, ["First.", "Longer line"]), (2, ["Second."])])

    def test_chapter_out_of_order_raises(self):
        lines = [Line("1", 300, 305, 5), Line("3", 300, 305, 5)]
        with self.assertRaises(ValueError):
            parse_english(lines)


if __name__ == "__main__":
    unittest.main()
