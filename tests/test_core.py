import tempfile
import unittest
from pathlib import Path

from mdtoc.core import (
    END_MARKER,
    START_MARKER,
    Heading,
    MissingMarkersError,
    parse_headings,
    plan,
    refresh,
    render_toc,
    slugify,
)

STALE = """# Demo

<!-- toc -->
<!-- tocstop -->

## Install

## Usage

### Flags

```
## Not a heading
```
"""


class SlugTest(unittest.TestCase):
    def test_words(self):
        self.assertEqual(slugify("Hello World"), "hello-world")

    def test_inline_markup(self):
        self.assertEqual(slugify("Use `--check` now"), "use-check-now")
        self.assertEqual(slugify("Read [the docs](docs.md)"), "read-the-docs")

    def test_empty_result(self):
        self.assertEqual(slugify("***"), "section")


class ParseTest(unittest.TestCase):
    def test_levels(self):
        levels = [heading.level for heading in parse_headings(STALE)]
        self.assertEqual(levels, [1, 2, 2, 3])

    def test_fence_skipped(self):
        texts = [heading.text for heading in parse_headings(STALE)]
        self.assertNotIn("Not a heading", texts)

    def test_duplicates(self):
        doc = "## Notes\n\n## Notes\n\n## Notes\n"
        slugs = [heading.slug for heading in parse_headings(doc)]
        self.assertEqual(slugs, ["notes", "notes-1", "notes-2"])

    def test_level_window(self):
        headings = parse_headings(STALE, min_level=2, max_level=2)
        self.assertEqual([h.text for h in headings], ["Install", "Usage"])


class RenderTest(unittest.TestCase):
    def test_indent_by_level(self):
        headings = [
            Heading(1, "Top", "top"),
            Heading(2, "Sub", "sub"),
            Heading(3, "Deep", "deep"),
        ]
        expected = "- [Top](#top)\n  - [Sub](#sub)\n    - [Deep](#deep)"
        self.assertEqual(render_toc(headings), expected)

    def test_empty(self):
        self.assertEqual(render_toc([]), "")


class RefreshTest(unittest.TestCase):
    def test_block_filled(self):
        out = refresh(STALE)
        block = (
            f"{START_MARKER}\n"
            "- [Demo](#demo)\n"
            "  - [Install](#install)\n"
            "  - [Usage](#usage)\n"
            "    - [Flags](#flags)\n"
            f"{END_MARKER}"
        )
        self.assertIn(block, out)

    def test_idempotent(self):
        once = refresh(STALE)
        self.assertEqual(refresh(once), once)

    def test_missing_markers(self):
        with self.assertRaises(MissingMarkersError):
            refresh("# Demo\n")


class MarkerTest(unittest.TestCase):
    def test_empty_document(self):
        doc = f"{START_MARKER}\n{END_MARKER}\n"
        self.assertEqual(refresh(doc), f"{START_MARKER}\n{END_MARKER}\n")

    def test_unclosed_pair(self):
        with self.assertRaises(MissingMarkersError):
            refresh(f"# Demo\n\n{START_MARKER}\n- [Demo](#demo)\n")


class PlanTest(unittest.TestCase):
    def test_reports_stale_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "README.md"
            path.write_text(STALE, encoding="utf-8")
            report, updated = plan(path)
            self.assertTrue(report.changed)
            self.assertEqual(report.count, 4)
            self.assertIn("[Demo](#demo)", updated)

    def test_reports_clean_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "README.md"
            path.write_text(refresh(STALE), encoding="utf-8")
            report, _ = plan(path)
            self.assertFalse(report.changed)


if __name__ == "__main__":
    unittest.main()
