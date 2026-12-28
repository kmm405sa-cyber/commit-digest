import unittest
from commit_digest.core import parse_subject, group_commits, summarize_authors, render_markdown, Commit


class TestParseSubject(unittest.TestCase):
    def test_conventional(self):
        t, s, b, d = parse_subject("feat: add export")
        self.assertEqual((t, s, b, d), ("feat", "", False, "add export"))

    def test_scoped_breaking(self):
        t, s, b, d = parse_subject("fix(api)!: drop legacy endpoint")
        self.assertEqual(t, "fix")
        self.assertEqual(s, "api")
        self.assertTrue(b)
        self.assertEqual(d, "drop legacy endpoint")

    def test_non_conventional(self):
        t, s, b, d = parse_subject("Update README")
        self.assertEqual(t, "other")
        self.assertEqual(d, "Update README")

    def test_unknown_type(self):
        t, s, b, d = parse_subject("wip: stuff")
        self.assertEqual(t, "other")
        self.assertEqual(d, "stuff")


class TestGroupAndRender(unittest.TestCase):
    def _c(self, type, desc, author="Alice", short="abc1234", scope="", breaking=False):
        return Commit(sha="x", short=short, author=author, date="2026-01-01",
                      subject=desc, type=type, scope=scope, breaking=breaking, description=desc)

    def test_group_order(self):
        commits = [self._c("chore", "bump"), self._c("feat", "add"), self._c("fix", "patch")]
        groups = group_commits(commits)
        self.assertEqual(list(groups.keys()), ["feat", "fix", "chore"])

    def test_summarize_authors(self):
        commits = [self._c("feat", "a", author="Bob"), self._c("feat", "b", author="Alice"),
                   self._c("fix", "c", author="Alice")]
        summary = summarize_authors(commits)
        self.assertEqual(summary[0], ("Alice", 2))
        self.assertEqual(summary[1], ("Bob", 1))

    def test_render_markdown(self):
        commits = [self._c("feat", "add export", author="Alice"), self._c("fix", "handle nil", author="Bob")]
        md = render_markdown(commits, range_label="Range: last 7 days")
        self.assertIn("# Commit Digest", md)
        self.assertIn("## ✨ Features", md)
        self.assertIn("## 🐛 Fixes", md)
        self.assertIn("add export (Alice) [`abc1234`]", md)
        self.assertIn("## Contributors", md)

    def test_render_empty(self):
        md = render_markdown([], range_label="Range: last 7 days")
        self.assertIn("No commits found", md)


if __name__ == "__main__":
    unittest.main()
