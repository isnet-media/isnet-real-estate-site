"""Check generated news pages and an expanded TLVNET Sites deployment archive."""

import argparse
import gzip
from pathlib import Path
import re
import sys


SITES_EXPANDED_LIMIT = 256 * 1024 * 1024
NEWS_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def check_generated_news(source, slugs):
    for slug in slugs:
        if not NEWS_SLUG.fullmatch(slug):
            raise ValueError(f"Expected a news slug, got {slug!r}")
        page = source / "public" / "news" / f"{slug}.html"
        if not page.is_file() or page.stat().st_size == 0:
            raise ValueError(f"No generated news page at {page}")


def check_archive(archive, limit=SITES_EXPANDED_LIMIT):
    with archive.open("rb") as raw:
        compressed = raw.read(2) == b"\x1f\x8b"
        raw.seek(0)
        stream = gzip.GzipFile(fileobj=raw, mode="rb") if compressed else raw
        with stream:
            expanded_size = 0
            while chunk := stream.read(1024 * 1024):
                expanded_size += len(chunk)
                if expanded_size > limit:
                    raise ValueError(f"Expanded archive exceeds {limit:,} bytes: {archive}")
    if expanded_size == 0:
        raise ValueError(f"Empty expanded archive: {archive}")
    return expanded_size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    pages = subcommands.add_parser("news", help="Check generated pages before building")
    pages.add_argument("source", type=Path)
    pages.add_argument("slugs", nargs="+")
    archive = subcommands.add_parser("archive", help="Check the final TAR before uploading")
    archive.add_argument("path", type=Path)
    args = parser.parse_args()

    try:
        if args.command == "news":
            check_generated_news(args.source, args.slugs)
            print(f"Found {len(args.slugs)} generated news pages.")
        else:
            size = check_archive(args.path)
            print(f"Expanded archive: {size:,} bytes. Headroom: {SITES_EXPANDED_LIMIT - size:,} bytes.")
    except (OSError, EOFError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
