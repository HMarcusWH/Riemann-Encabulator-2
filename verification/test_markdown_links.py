"""Regression controls for offline repository and extracted-package navigation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest

from document_index import INDEX, render
from check_markdown_links import GUIDE_REVISION, PinnedTree, check, check_core_links


class Navigation(unittest.TestCase):
    def audit(self, source, packaged=False):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {
                "docs/index.md": source,
                "docs/target (1).md": "# Über A&B\n\n# Über A&B\n\n"
                                      "## [Step](https://example.org) `_raw_`\n\n"
                                      "Other section\n=============\n\n<a id='Manual'></a>\n",
                "dir/README.md": "# Directory\n",
                "code.py": "one\ntwo\n",
            }
            for name, body in files.items():
                (root / name).parent.mkdir(exist_ok=True, parents=True)
                (root / name).write_text(body, encoding="utf-8")
            package = {"docs/index.md": ("docs", {name for name in files if name.startswith("docs/")})}
            return check(root, set(files), package if packaged else {})

    def test_links_and_hidden_examples(self):
        source = """# Test
[unicode](<target (1).md#über-ab-1> "optional title") and [go][Example].
[example]: target%20(1).md#step-_raw_
[other](target%20(1).md#other-section) [manual](target%20(1).md#Manual)
[lines](../code.py#L1-L2) [folder](../dir#directory)
<a href="#test">here</a>
`[ignore](absent)` <!-- [ignore](also-absent) -->
~~~~
[fake](nonexistent)
~~~
~~~~
````md
```
[fake](nonexistent)
```
````
"""
        counts, errors = self.audit(source)
        self.assertEqual(errors, [])
        self.assertEqual(counts["local"], 7)

    def test_display_math_preserves_surrounding_links_and_line_numbers(self):
        source = r"""[valid](../code.py)
$$
h_n=[z^n](\xi'/\xi)(3/2+2z/(1-z))
$$
[broken](missing.md)
"""
        counts, errors = self.audit(source)
        self.assertEqual(counts["local"], 2)
        self.assertEqual(errors, ["docs/index.md:5: missing target: missing.md"])

    def test_unpaired_or_midline_dollars_do_not_hide_links(self):
        for source in ("$$\n[link](missing.md)", "Cost $$ [link](missing.md) $$",
                       "$$\n[link](missing.md)\n$$\nx=1\n$$"):
            with self.subTest(source=source):
                self.assertIn("missing target: missing.md", self.audit(source)[1][0])

    def test_falsified_anchors_paths_and_refs(self):
        for href in ("missing", "../CODE.py", "../code.py#L3", "../code.py#L2-L1",
                     "target%20(1).md#manual", "../dir#absent", "../../outside"):
            with self.subTest(href=href):
                self.assertTrue(self.audit(f"[bad]({href})")[1])
        self.assertTrue(self.audit("[bad][undefined]")[1])
        self.assertTrue(self.audit("[use][id]\n\n[id]: missing")[1])
        self.assertTrue(self.audit("~~~\n[hidden](a)")[1])

    def test_reader_can_reach_subtrees_but_not_disconnected_cycles(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "guide").mkdir()
            files = {
                "README.md": "[guide](guide/)\n",
                "guide/README.md": "[A](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/a.md#test)\n",
                "a.md": "# Test\n\n[B](b.md)\n",
                "b.md": "[A](a.md)\n",
            }
            for path, body in files.items():
                (root / path).write_text(body, encoding="utf-8")
            self.assertEqual(check(root, set(files), {})[1], [])
            # A link into an older release cannot provide a path to the live guide.
            (root / "guide/README.md").write_text(files["guide/README.md"].replace("/main/", "/abc/"),
                                                  encoding="utf-8")
            self.assertEqual(check(root, set(files), {})[1], [
                "a.md: no navigation path from README.md", "b.md: no navigation path from README.md",
            ])

    def test_core_preflight_rejects_checkout_only_guide(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "Cargo.toml").write_text("""[package]
name = "riemann-encabulator-2"
publish = ["crates-io"]
include = ["/README.md", "/CHANGELOG.md", "/docs/API.md"]
[lib]
name = "riemann_encabulator"
""", encoding="utf-8")
            (root / "docs/API.md").write_text("# API\n", encoding="utf-8")
            (root / "docs/RESEARCH_METHODS.md").write_text(
                "# Screened recurrence search\n", encoding="utf-8")
            target = "docs/RESEARCH_METHODS.md#screened-recurrence-search"
            remote = "https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/"
            valid = f"[API](docs/API.md#api) [research]({remote}{target})\n"
            pages = ("README.md", "CHANGELOG.md")
            for name in pages:
                (root / name).write_text(valid, encoding="utf-8")
            tracked = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(check_core_links(root, tracked), 2)
            for name in pages:
                with self.subTest(page=name):
                    (root / name).write_text(f"[research]({target})\n", encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "missing packaged documentation link: " + name):
                        check_core_links(root, tracked)
                    (root / name).write_text(valid, encoding="utf-8")

    def test_release_links_check_real_headings(self):
        url = f"https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/{GUIDE_REVISION}/dir/README.md"
        counts, errors = self.audit(f"[ok]({url}#directory)", True)
        self.assertEqual(errors, [])
        self.assertEqual(counts["release-guide"], 1)
        self.assertTrue(self.audit(f"[bad]({url}#missing)", True)[1])

    def test_archive_boundary_and_repo_links(self):
        base = "https://github.com/HMarcusWH/Riemann-Encabulator-2"
        counts, errors = self.audit(f"[ok]({base}/blob/main/code.py#L1) [pin]({base}/blob/abc/older.md)", True)
        self.assertEqual(errors, [])
        self.assertEqual((counts["current-main"], counts["external"]), (1, 2))
        for href in ("../code.py", "..", f"{base}/blob/main/missing"):
            with self.subTest(href=href):
                self.assertTrue(self.audit(f"[bad]({href})", True)[1])

    def pinned_repository(self, root):
        """A repository whose worktree has moved on from its only commit."""
        git = ["git", "-c", "user.name=control", "-c", "user.email=control@invalid",
               "-c", "commit.gpgsign=false", "-C", str(root)]
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        (root / "dir").mkdir()
        (root / "dir/README.md").write_text("# Old Heading\n", encoding="utf-8")
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-q", "-m", "pin"], check=True)
        revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        (root / "dir/README.md").write_text("# Directory\n", encoding="utf-8")
        (root / "late.json").write_text("{}\n", encoding="utf-8")
        return revision

    def test_release_links_resolve_against_the_pinned_tree(self):
        """A pinned link serves the tree at its commit, so the worktree cannot answer for it."""
        remote = f"https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/{GUIDE_REVISION}"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            revision = self.pinned_repository(root)
            (root / "README.md").write_text(
                f"# Test\n[renamed]({remote}/dir/README.md#directory)\n"
                f"[later]({remote}/late.json)\n[kept]({remote}/dir/README.md#old-heading)\n",
                encoding="utf-8")
            files = {"README.md", "dir/README.md", "late.json"}

            # Resolved against the worktree the two breaks are invisible and the
            # one link that does serve a heading is reported instead.
            stale = check(root, files, {})[1]
            self.assertEqual(len(stale), 1, stale)
            self.assertIn("#old-heading", stale[0])

            errors = check(root, files, {}, PinnedTree(root, revision))[1]
            self.assertEqual(len(errors), 2, errors)
            self.assertIn("missing heading or explicit anchor at the pinned revision", errors[0])
            self.assertIn("missing target at the pinned revision", errors[1])

    def test_pinned_tree_refuses_a_revision_it_cannot_read(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            revision = self.pinned_repository(root)
            with self.assertRaisesRegex(ValueError, "full commit object ID"):
                PinnedTree(root, revision[:12])
            with self.assertRaisesRegex(ValueError, "Pinned navigation unavailable"):
                PinnedTree(root, "0" * 40)


class CompleteIndex(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.files = {
            "README.md": "# Project\n\n[All files](docs/DOCUMENT_INDEX.md)\n",
            "docs/README.md": "# Guides\n\n[All files](DOCUMENT_INDEX.md)\n",
            "docs/a (1).md": "# Arithmetic [and](README.md) `arrays`\n",
            "reports/One [trial].pdf": "", "docs/map.html": "", "LICENSE": "",
            "component/NOTICE": "", "CITATION.cff": "", "record.txt": "", "trial.log": "",
            "tools/replay.py": "",
        }
        for name, content in self.files.items():
            (self.root / name).parent.mkdir(exist_ok=True, parents=True)
            self.put(name, content)
        self.put(INDEX, render(self.root, self.files))

    def put(self, name, content):
        self.files[name] = content
        (self.root / name).write_text(content, encoding="utf-8", newline="\n")

    def errors(self):
        return "\n".join(check(self.root, set(self.files), {})[1])

    def test_inventory_includes_downloads_and_notices_and_skips_source(self):
        self.assertEqual(self.errors(), "")
        self.assertEqual(self.files[INDEX], render(self.root, reversed(self.files)))
        for text in ("One%20%5Btrial%5D.pdf", "map.html", "component/NOTICE", "CITATION.cff",
                     "record.txt", "trial.log", "LICENSE", "a%20%281%29.md"):
            self.assertIn(text, self.files[INDEX])
        self.assertNotIn("replay.py", self.files[INDEX])
        self.assertNotIn("](DOCUMENT_INDEX.md)", self.files[INDEX])

    def test_entries_must_be_visible_and_up_to_date(self):
        self.put("docs/a (1).md", "# New title\n")
        self.assertIn("stale index", self.errors())
        self.put("new report.pdf", "")
        self.assertIn("missing direct link to new report.pdf", self.errors())
        self.put(INDEX, "```\n" + render(self.root, self.files) + "```\n")
        self.assertIn("missing direct link to docs/map.html", self.errors())

    def test_other_paths_do_not_replace_the_direct_link(self):
        self.put("README.md", "[Other guides](docs/README.md)\n\n`[All](docs/DOCUMENT_INDEX.md)`\n")
        self.assertIn("README.md: missing direct link to " + INDEX, self.errors())
        self.put("docs/README.md", "# Guides\n")
        self.assertIn("docs/README.md: missing direct link to " + INDEX, self.errors())

    def test_new_markdown_titles_are_escaped(self):
        self.put("extra.md", "# [Title](README.md) *x* <tag> [brackets]\n")
        self.put(INDEX, render(self.root, self.files))
        self.assertEqual(self.errors(), "")
        self.assertIn(r"Title \*x\* &lt;tag&gt; \[brackets\]", self.files[INDEX])


if __name__ == "__main__":
    unittest.main()
