#!/usr/bin/env python3
"""Post-process pandoc HTML output.

- Removes the pandoc-generated title block header (duplicate of in-body title)
- Fixes image paths: dist/diagrams/foo.svg → diagrams/foo.svg
- Copies diagram SVGs alongside the HTML
"""

import re
import sys


def clean(text: str) -> str:
    # Remove pandoc's title-block header (title, author, date) — the body has its own
    text = re.sub(
        r"<header id=\"title-block-header\">.*?</header>",
        "",
        text,
        flags=re.DOTALL,
    )

    # Fix image paths so they resolve next to the HTML: a living paper references
    # figures root-absolutely (/dist/diagrams/foo.svg), a frozen paper relatively
    # (dist/diagrams/foo.svg); both become diagrams/foo.svg, and the Makefile copies
    # the SVGs alongside the output.
    text = re.sub(r'src="/?dist/', 'src="', text)

    return text


def empty_tables(text: str) -> int:
    """Tables that lost their body. Pandoc flattens one level only, so a table whose rows are
    built by two nested maps typesets in the PDF and arrives here with a header and no rows."""
    tables = re.findall(r"<table.*?</table>", text, flags=re.DOTALL)
    return sum(len(re.findall(r"<tr\b", t)) == 1 for t in tables)


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <file.html>", file=sys.stderr)
        return 1

    path = sys.argv[1]
    with open(path) as f:
        text = f.read()

    if lost := empty_tables(text):
        print(f"{path}: {lost} table(s) with a header and no rows", file=sys.stderr)
        return 1

    with open(path, "w") as f:
        f.write(clean(text))

    return 0


if __name__ == "__main__":
    sys.exit(main())
