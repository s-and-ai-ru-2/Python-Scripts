"""Render banner text in ASCII art using pyfiglet.

Input/output contract (lines 1-6):
- Inputs: `label` (str, default `"Dhanush N"`), `font` (str, default `"slant"`).
  Optional dependency parameters (`figlet_factory`, `system_fn`, `output_fn`)
  default to `Figlet`, `os.system`, and `print`.
- Returns: rendered ASCII art string from `Figlet(font=font).renderText(label)`.
- Observable side effects: invokes `system_fn("cls")`,
  `system_fn("mode con: cols=75 lines=30")`, and `output_fn(rendered)` without
  mutating the input strings.
"""

import os
from pyfiglet import Figlet


def render_font_art(
    label="Dhanush N",
    font="slant",
    figlet_factory=Figlet,
    system_fn=os.system,
    output_fn=print,
):
    """Render `label` with `font`, apply console commands, print, and return text."""
    figlet = figlet_factory(font=font)
    system_fn("cls")
    system_fn("mode con: cols=75 lines=30")
    rendered = figlet.renderText(label)
    output_fn(rendered)
    return rendered


if __name__ == "__main__":
    text = Figlet(font="slant")
    render_font_art(
        "Dhanush N",
        font="slant",
        figlet_factory=lambda font="slant": text,
    )