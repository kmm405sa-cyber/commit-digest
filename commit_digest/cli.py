from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import read_commits, render_markdown


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="commit-digest",
        description="Turn git history into a clean changelog/standup digest.",
    )
    p.add_argument("--repo", default=".", help="Path to the git repository (default: current directory)")
    p.add_argument("--since", default=None, help='Start time window, e.g. "7 days ago" (git date format)')
    p.add_argument("--until", default=None, help="End time window (git date format)")
    p.add_argument("--from", dest="from_ref", default=None, help="Start ref/tag/commit (range mode)")
    p.add_argument("--to", dest="to_ref", default=None, help="End ref/tag/commit (range mode, default: HEAD)")
    p.add_argument("--author", default=None, help="Filter by author (substring match, passed to git)")
    p.add_argument("--include-merges", action="store_true", help="Include merge commits (default: skip)")
    p.add_argument("--max", type=int, default=200, help="Maximum commits to read (default: 200)")
    p.add_argument("--format", choices=["md", "json"], default="md", help="Output format (default: md)")
    p.add_argument("--title", default="Commit Digest", help="Digest title")
    p.add_argument("-o", "--output", default=None, help="Write output to a file instead of stdout")
    return p


def _range_label(args) -> str:
    if args.from_ref or args.to_ref:
        frm = args.from_ref or "(root)"
        to = args.to_ref or "HEAD"
        return f"Range: {frm}..{to}"
    parts = []
    if args.since:
        parts.append(f"since {args.since}")
    if args.until:
        parts.append(f"until {args.until}")
    return "Range: " + (", ".join(parts) if parts else "latest commits")


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        commits = read_commits(
            cwd=args.repo,
            since=args.since,
            until=args.until,
            from_ref=args.from_ref,
            to_ref=args.to_ref,
            author=args.author,
            include_merges=args.include_merges,
            max_count=args.max,
        )
        if args.format == "json":
            out = json.dumps([c.to_dict() for c in commits], indent=2)
        else:
            out = render_markdown(commits, title=args.title, range_label=_range_label(args))

        if args.output:
            Path(args.output).write_text(out, encoding="utf-8")
            print(f"Wrote digest to {args.output} ({len(commits)} commit(s))")
        else:
            # Be tolerant of Windows consoles that can't render emoji.
            try:
                print(out)
            except UnicodeEncodeError:
                sys.stdout.buffer.write((out + "\n").encode("utf-8", errors="replace"))
        return 0
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
