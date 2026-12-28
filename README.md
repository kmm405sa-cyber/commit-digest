# commit-digest

A zero-dependency Python CLI that turns your recent Git history into a clean, shareable **changelog / standup digest**.

It groups commits by type (conventional commits), attributes work by author, and outputs Markdown you can paste into a PR, release note, or status update.

## Why
Writing "what changed" is repetitive. commit-digest reads the git log you already have and produces a tidy summary in seconds.

## Features
- Groups commits by conventional type (eat, ix, docs, chore, efactor, 	est, etc.)
- Time window (--since "7 days ago", --until) or ref range (--from v1.0.0 --to HEAD)
- Optional author filter
- Markdown or JSON output
- Skips merge commits by default
- No dependencies beyond Python 3.9+ and Git

## Install
`ash
git clone https://github.com/<your-username>/commit-digest.git
cd commit-digest
python -m commit_digest --help
`

Or:
`ash
pip install .
commit-digest --help
`

## Usage
Digest the last 7 days:
`ash
python -m commit_digest --since "7 days ago"
`

Digest between two refs (great for release notes):
`ash
python -m commit_digest --from v1.0.0 --to v1.1.0
`

Filter by author and emit JSON:
`ash
python -m commit_digest --since "14 days ago" --author "Alice" --format json
`

Write to a file:
`ash
python -m commit_digest --since "7 days ago" -o DIGEST.md
`

## Example output
`markdown
# Commit Digest
_Range: last 7 days · 5 commit(s)_

## ✨ Features
- add CSV export for reports (Alice) [1b2c3d]

## 🐛 Fixes
- handle empty config file (Bob) [d4e5f6a]

## 🧹 Chores
- bump dependencies (Alice) [7a8b9c]

## Contributors
- Alice (3)
- Bob (2)
`

## Notes
- Commit type is detected from Conventional Commits (	ype: subject or 	ype(scope): subject). Non-matching commits go under "Other".
- The tool reads your local git log; it does not contact any remote service.

## Development
`ash
python -m unittest discover -s tests -v
`

## License
MIT
