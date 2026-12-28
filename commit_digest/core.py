from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

# Conventional commit types -> (heading, emoji)
TYPE_META: Dict[str, Tuple[str, str]] = {
    "feat": ("Features", "✨"),
    "fix": ("Fixes", "🐛"),
    "docs": ("Documentation", "📝"),
    "refactor": ("Refactors", "♻️"),
    "perf": ("Performance", "⚡"),
    "test": ("Tests", "✅"),
    "build": ("Build", "📦"),
    "ci": ("CI", "🤖"),
    "chore": ("Chores", "🧹"),
    "style": ("Style", "🎨"),
    "revert": ("Reverts", "⏪"),
}
TYPE_ORDER = list(TYPE_META.keys()) + ["other"]

CC_RE = re.compile(
    r"^(?P<type>[a-zA-Z]+)"
    r"(?:\((?P<scope>[^)]+)\))?"
    r"(?P<breaking>!)?"
    r":\s*(?P<subject>.+)$"
)


@dataclass
class Commit:
    sha: str
    short: str
    author: str
    date: str
    subject: str
    type: str = "other"
    scope: str = ""
    breaking: bool = False
    description: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def parse_subject(subject: str) -> Tuple[str, str, bool, str]:
    """Return (type, scope, breaking, description) from a subject line."""
    m = CC_RE.match(subject.strip())
    if not m:
        return "other", "", False, subject.strip()
    ctype = m.group("type").lower()
    scope = (m.group("scope") or "").strip()
    breaking = bool(m.group("breaking")) or "BREAKING CHANGE" in subject
    desc = m.group("subject").strip()
    if ctype not in TYPE_META:
        # unknown but conventional-shaped (e.g. "wip:") -> bucket as other but keep desc
        return "other", scope, breaking, desc
    return ctype, scope, breaking, desc


def _run_git(args: List[str], cwd: Optional[str] = None) -> str:
    r = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode != 0:
        msg = (r.stderr or r.stdout or "").strip()
        raise RuntimeError(msg or f"git {' '.join(args)} failed")
    return r.stdout


def read_commits(
    cwd: Optional[str] = None,
    since: Optional[str] = None,
    until: Optional[str] = None,
    from_ref: Optional[str] = None,
    to_ref: Optional[str] = None,
    author: Optional[str] = None,
    include_merges: bool = False,
    max_count: int = 200,
) -> List[Commit]:
    """Read commits from git log.

    Either use (from_ref, to_ref) range OR (since/until) window.
    """
    # Use a record separator to be robust against '|' in subjects.
    fmt = "%H%x1f%h%x1f%an%x1f%ad%x1f%s%x1e"
    args = ["log", f"--pretty=format:{fmt}", "--date=short", f"--max-count={max_count}"]
    if not include_merges:
        args.append("--no-merges")
    if since:
        args.append(f"--since={since}")
    if until:
        args.append(f"--until={until}")
    if author:
        args.append(f"--author={author}")

    if from_ref or to_ref:
        # range mode
        if from_ref and to_ref:
            args.append(f"{from_ref}..{to_ref}")
        elif to_ref:
            args.append(to_ref)
        else:
            # from_ref only -> from_ref..HEAD
            args.append(f"{from_ref}..HEAD")

    out = _run_git(args, cwd=cwd)
    commits: List[Commit] = []
    for record in out.split("\x1e"):
        record = record.strip()
        if not record:
            continue
        parts = record.split("\x1f")
        if len(parts) < 5:
            continue
        sha, short, author_name, date, subject = parts[:5]
        ctype, scope, breaking, desc = parse_subject(subject)
        commits.append(Commit(
            sha=sha.strip(),
            short=short.strip(),
            author=author_name.strip(),
            date=date.strip(),
            subject=subject.strip(),
            type=ctype,
            scope=scope,
            breaking=breaking,
            description=desc,
        ))
    return commits


def group_commits(commits: List[Commit]) -> Dict[str, List[Commit]]:
    groups: Dict[str, List[Commit]] = {}
    for c in commits:
        groups.setdefault(c.type, []).append(c)
    # return in stable order
    ordered: Dict[str, List[Commit]] = {}
    for k in TYPE_ORDER:
        if k in groups:
            ordered[k] = groups[k]
    # any unknown types not in TYPE_ORDER
    for k, v in groups.items():
        if k not in ordered:
            ordered[k] = v
    return ordered


def summarize_authors(commits: List[Commit]) -> List[Tuple[str, int]]:
    counts: Dict[str, int] = {}
    for c in commits:
        counts[c.author] = counts.get(c.author, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))


def render_markdown(
    commits: List[Commit],
    title: str = "Commit Digest",
    range_label: Optional[str] = None,
) -> str:
    lines: List[str] = []
    lines.append(f"# {title}")
    meta_parts = []
    if range_label:
        meta_parts.append(range_label)
    meta_parts.append(f"{len(commits)} commit(s)")
    lines.append(f"_{' · '.join(meta_parts)}_")
    lines.append("")

    if not commits:
        lines.append("No commits found for the selected range.")
        lines.append("")
        return "\n".join(lines)

    grouped = group_commits(commits)
    for ctype, items in grouped.items():
        label, emoji = TYPE_META.get(ctype, ("Other", "📌"))
        lines.append(f"## {emoji} {label}")
        for c in items:
            scope_prefix = f"**{c.scope}**: " if c.scope else ""
            breaking = " **BREAKING**" if c.breaking else ""
            lines.append(f"- {scope_prefix}{c.description}{breaking} ({c.author}) [`{c.short}`]")
        lines.append("")

    lines.append("## Contributors")
    for name, count in summarize_authors(commits):
        lines.append(f"- {name} ({count})")
    lines.append("")
    return "\n".join(lines)
