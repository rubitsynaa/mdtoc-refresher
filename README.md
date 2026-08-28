# mdtoc-refresher

Markdown tables of contents rot. Headings get renamed, sections move, and the
list between the markers keeps pointing at anchors that no longer exist. This
tool rewrites that one block and leaves everything else alone.

Drop a pair of markers where the list should live:

```
<!-- toc -->
<!-- tocstop -->
```

## What it does

- scans ATX headings, levels 1 to 3 by default
- ignores anything inside fenced code blocks
- strips inline links and code spans before building the anchor
- disambiguates repeats the way GitHub does: `notes`, `notes-1`, `notes-2`
- keeps the surrounding bytes untouched, so diffs stay small
- exits 1 when `--check` finds a stale block, 2 when markers are missing

## Usage

```
mdtoc README.md
mdtoc README.md --check
mdtoc docs/*.md --dry-run --max-level 4
```

`--dry-run` prints the rewritten document to stdout and writes nothing.

## Caveats

- setext headings (`===` underlines) are not detected
- anchors assume GitHub slug rules; other renderers may disagree
- indentation is two spaces per heading level jump
- the marker pair has to exist, the tool will not create one
- only the first marker pair in a file is refreshed

## Tests

```
python -m unittest discover -s tests
```
