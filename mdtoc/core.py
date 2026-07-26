"""Rebuild the table of contents block in a markdown document."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

START_MARKER = "<!-- toc -->"
END_MARKER = "<!-- tocstop -->"

HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
LINK_RE = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
CODE_RE = re.compile(r"`([^`]*)`")
JUNK_RE = re.compile(r"[^a-z0-9 _-]")
SPACE_RE = re.compile(r"[\s_]+")
DASH_RE = re.compile(r"-{2,}")


class MissingMarkersError(ValueError):
    """Raised when the toc marker pair is absent or only half written."""


@dataclass(frozen=True)
class Heading:
    level: int
    text: str
    slug: str

    def as_link(self) -> str:
        return f"[{self.text}](#{self.slug})"


@dataclass
class TocReport:
    path: Path
    headings: list[Heading] = field(default_factory=list)
    changed: bool = False

    @property
    def count(self) -> int:
        return len(self.headings)


def slugify(text: str) -> str:
    plain = LINK_RE.sub(r"\1", text)
    plain = CODE_RE.sub(r"\1", plain)
    plain = plain.strip().lower()
    plain = JUNK_RE.sub("", plain)
    plain = SPACE_RE.sub("-", plain)
    plain = DASH_RE.sub("-", plain).strip("-")
    return plain or "section"


def claim_slug(slug: str, seen: dict[str, int]) -> str:
    if slug not in seen:
        seen[slug] = 1
        return slug
    index = seen[slug]
    candidate = f"{slug}-{index}"
    while candidate in seen:
        index += 1
        candidate = f"{slug}-{index}"
    seen[slug] = index + 1
    seen[candidate] = 1
    return candidate


def parse_headings(text: str, min_level: int = 1, max_level: int = 3) -> list[Heading]:
    headings: list[Heading] = []
    seen: dict[str, int] = {}
    fence_char = ""
    for line in text.splitlines():
        stripped = line.lstrip()
        if fence_char:
            if stripped.startswith(fence_char * 3):
                fence_char = ""
            continue
        opening = FENCE_RE.match(line)
        if opening:
            fence_char = opening.group(1)[0]
            continue
        match = HEADING_RE.match(line)
        if match is None:
            continue
        level = len(match.group(1))
        if level < min_level or level > max_level:
            continue
        label = match.group(2).strip()
        slug = claim_slug(slugify(label), seen)
        headings.append(Heading(level=level, text=label, slug=slug))
    return headings


def render_toc(headings: list[Heading], bullet: str = "-", indent: str = "  ") -> str:
    if not headings:
        return ""
    base = min(heading.level for heading in headings)
    lines: list[str] = []
    for heading in headings:
        depth = max(0, heading.level - base)
        lines.append(f"{indent * depth}{bullet} {heading.as_link()}")
    return "\n".join(lines)


def marker_span(text: str) -> tuple[int, int] | None:
    start = text.find(START_MARKER)
    if start < 0:
        return None
    end = text.find(END_MARKER, start + len(START_MARKER))
    if end < 0:
        return None
    return start, end


def refresh(text: str, min_level: int = 1, max_level: int = 3) -> str:
    span = marker_span(text)
    if span is None:
        raise MissingMarkersError(f"expected {START_MARKER} and {END_MARKER}")
    start, end = span
    body = render_toc(parse_headings(text, min_level, max_level))
    if body:
        block = f"{START_MARKER}\n{body}\n{END_MARKER}"
    else:
        block = f"{START_MARKER}\n{END_MARKER}"
    return text[:start] + block + text[end + len(END_MARKER):]


def plan(path: Path, min_level: int = 1, max_level: int = 3) -> tuple[TocReport, str]:
    original = path.read_text(encoding="utf-8")
    headings = parse_headings(original, min_level, max_level)
    updated = refresh(original, min_level, max_level)
    report = TocReport(path=path, headings=headings, changed=updated != original)
    return report, updated
