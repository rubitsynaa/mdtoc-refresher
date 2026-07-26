"""mdtoc keeps markdown tables of contents in sync with the headings around them."""

from .core import (
    Heading,
    MissingMarkersError,
    TocReport,
    parse_headings,
    plan,
    refresh,
    render_toc,
    slugify,
)

__all__ = [
    "Heading",
    "MissingMarkersError",
    "TocReport",
    "parse_headings",
    "plan",
    "refresh",
    "render_toc",
    "slugify",
]

__version__ = "0.1.0"
