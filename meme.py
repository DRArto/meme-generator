"""Meme Generator — Day 11 of a 99-projects series.

An original, dependency-free Python meme generator. Templates are simple
colour panels (no copyrighted images), captions are wrapped and auto-sized,
and each meme renders to a self-contained SVG you can open in any browser.
Everything runs offline; no API key and no image library needed.
"""

from __future__ import annotations

import argparse
import html
import json
import random
import re
import textwrap
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Template:
    """A reusable meme background: a name, colours and search tags."""

    name: str
    background: str
    accent: str
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("template name must not be empty")
        for colour in (self.background, self.accent):
            if not (colour.startswith("#") and len(colour) == 7):
                raise ValueError(f"colour must look like #RRGGBB, got {colour!r}")


BUILTIN_TEMPLATES: tuple[Template, ...] = (
    Template("midnight-thoughts", "#1B1F3B", "#FFD166", ("night", "thinking")),
    Template("sunrise-win", "#FFF3E2", "#E4572E", ("morning", "win")),
    Template("forest-focus", "#123332", "#8FE388", ("calm", "focus")),
    Template("neon-arcade", "#12002F", "#00F5D4", ("gaming", "retro")),
    Template("paper-note", "#F7F3E9", "#33415C", ("study", "school")),
)


def clean_text(text: str) -> str:
    """Drop control characters (they break SVG) and collapse whitespace."""
    without_controls = "".join(
        ch if ch.isprintable() or ch in " \t\n" else " " for ch in text
    )
    return " ".join(without_controls.split())


def wrap_caption(text: str, width: int = 22) -> list[str]:
    """Upper-case and word-wrap a caption for the classic meme look."""
    cleaned = clean_text(text).upper()
    if not cleaned:
        return []
    return textwrap.wrap(cleaned, width=width)


def font_size_for(lines: list[str]) -> int:
    """Shrink the font as captions get longer so text stays on the panel."""
    longest = max((len(line) for line in lines), default=0)
    if longest <= 12:
        return 44
    if longest <= 18:
        return 38
    if longest <= 24:
        return 32
    return 26


@dataclass
class Meme:
    template: str
    top_text: str = ""
    bottom_text: str = ""
    likes: int = 0
    id: int = 0

    def caption(self) -> str:
        parts = [clean_text(p) for p in (self.top_text, self.bottom_text)]
        parts = [p for p in parts if p]
        return " / ".join(parts)


class MemeGenerator:
    """Create, render, search and rank memes built from templates."""

    def __init__(self, templates: tuple[Template, ...] = BUILTIN_TEMPLATES) -> None:
        self._templates: dict[str, Template] = {}
        for template in templates:
            self.add_template(template)
        self._memes: list[Meme] = []
        self._next_id = 1

    # -- templates ---------------------------------------------------------
    def add_template(self, template: Template) -> None:
        key = template.name.lower()
        if key in self._templates:
            raise ValueError(f"template {template.name!r} already exists")
        self._templates[key] = template

    def templates(self, tag: str | None = None) -> list[Template]:
        found = list(self._templates.values())
        if tag:
            wanted = tag.lower()
            found = [t for t in found if wanted in (x.lower() for x in t.tags)]
        return sorted(found, key=lambda t: t.name)

    def random_template(self, seed: int | None = None) -> Template:
        return random.Random(seed).choice(self.templates())

    # -- memes -------------------------------------------------------------
    def create(self, template: str, top_text: str = "", bottom_text: str = "") -> Meme:
        key = template.lower()
        if key not in self._templates:
            raise KeyError(f"unknown template {template!r}")
        if not top_text.strip() and not bottom_text.strip():
            raise ValueError("a meme needs top text, bottom text, or both")
        meme = Meme(
            template=self._templates[key].name,
            top_text=top_text.strip(),
            bottom_text=bottom_text.strip(),
            id=self._next_id,
        )
        self._next_id += 1
        self._memes.append(meme)
        return meme

    def like(self, meme_id: int) -> Meme:
        for meme in self._memes:
            if meme.id == meme_id:
                meme.likes += 1
                return meme
        raise KeyError(f"unknown meme id {meme_id}")

    def memes(self) -> list[Meme]:
        return list(self._memes)

    def search(self, query: str) -> list[Meme]:
        needle = query.lower()
        return [
            m for m in self._memes
            if needle in m.caption().lower() or needle in m.template.lower()
        ]

    def trending(self, limit: int = 5) -> list[Meme]:
        return sorted(self._memes, key=lambda m: (-m.likes, m.id))[:limit]

    # -- accessibility / sharing ------------------------------------------
    def alt_text(self, meme: Meme) -> str:
        """Plain-language description for screen readers and alt attributes."""
        template = self._templates[meme.template.lower()]
        return (
            f"Meme on the {template.name} template. "
            f"Top text: {clean_text(meme.top_text) or '(none)'}. "
            f"Bottom text: {clean_text(meme.bottom_text) or '(none)'}."
        )

    def share_text(self, meme: Meme) -> str:
        """One-line caption to paste when sharing the meme elsewhere."""
        hashtag = re.sub(r"[^A-Za-z0-9]", "", meme.template)
        return f"{meme.caption()} #{hashtag} #memes"

    # -- rendering ---------------------------------------------------------
    def render_svg(self, meme: Meme, width: int = 640, height: int = 480) -> str:
        """Render one meme as a standalone SVG string (text is escaped)."""
        template = self._templates[meme.template.lower()]
        top_lines = wrap_caption(meme.top_text)
        bottom_lines = wrap_caption(meme.bottom_text)
        size = font_size_for(top_lines + bottom_lines)
        line_height = int(size * 1.15)

        def text_block(lines: list[str], first_y: int) -> str:
            rows = []
            for index, line in enumerate(lines):
                y = first_y + index * line_height
                rows.append(
                    f'<text x="{width // 2}" y="{y}" text-anchor="middle" '
                    f'font-family="Arial, sans-serif" font-size="{size}" '
                    f'font-weight="bold" fill="#FFFFFF" stroke="#000000" '
                    f'stroke-width="2">{html.escape(line)}</text>'
                )
            return "\n  ".join(rows)

        bottom_first_y = height - 24 - (len(bottom_lines) - 1) * line_height
        parts = [
            (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
             f'height="{height}" viewBox="0 0 {width} {height}">'),
            f"  <title>{html.escape(self.alt_text(meme))}</title>",
            f'  <rect width="{width}" height="{height}" fill="{template.background}"/>',
            (f'  <rect x="16" y="16" width="{width - 32}" '
             f'height="{height - 32}" fill="none" '
             f'stroke="{template.accent}" stroke-width="6"/>'),
        ]
        if top_lines:
            parts.append("  " + text_block(top_lines, 24 + size))
        if bottom_lines:
            parts.append("  " + text_block(bottom_lines, bottom_first_y))
        parts.append("</svg>")
        return "\n".join(parts) + "\n"

    # -- persistence -------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "templates": [asdict(t) for t in self.templates()],
            "memes": [asdict(m) for m in self._memes],
        }

    @classmethod
    def from_dict(cls, data: dict) -> MemeGenerator:
        templates = tuple(
            Template(
                name=t["name"],
                background=t["background"],
                accent=t["accent"],
                tags=tuple(t.get("tags", ())),
            )
            for t in data.get("templates", [])
        )
        generator = cls(templates or BUILTIN_TEMPLATES)
        for raw in data.get("memes", []):
            meme = generator.create(raw["template"], raw.get("top_text", ""),
                                    raw.get("bottom_text", ""))
            meme.likes = int(raw.get("likes", 0))
        return generator

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> MemeGenerator:
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))



def demo() -> None:
    generator = MemeGenerator()
    first = generator.create(
        "midnight-thoughts",
        "One more episode, I said",
        "It is now 3 AM",
    )
    second = generator.create(
        "sunrise-win",
        "Woke up at 5 AM",
        "Day 11 of building in public",
    )
    for _ in range(7):
        generator.like(first.id)
    for _ in range(3):
        generator.like(second.id)
    print(f"{len(generator.templates())} templates, {len(generator.memes())} memes")
    for meme in generator.trending():
        print(f"[{meme.template}] {meme.caption()} ({meme.likes} likes)")
    print(f"SVG preview: {len(generator.render_svg(first))} characters")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate caption memes as SVG.")
    parser.add_argument("--list-templates", action="store_true",
                        help="list template names and tags")
    parser.add_argument("--template", default="midnight-thoughts",
                        help="template name (see --list-templates)")
    parser.add_argument("--top", default="", help="top caption text")
    parser.add_argument("--bottom", default="", help="bottom caption text")
    parser.add_argument("--output", default="",
                        help="write the SVG to this file instead of printing it")
    args = parser.parse_args(argv)

    generator = MemeGenerator()
    if args.list_templates:
        for template in generator.templates():
            tags = ", ".join(template.tags) or "no tags"
            print(f"{template.name} ({tags})")
        return 0
    if not args.top and not args.bottom:
        demo()
        return 0
    meme = generator.create(args.template, args.top, args.bottom)
    svg = generator.render_svg(meme)
    if args.output:
        Path(args.output).write_text(svg, encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(svg, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
