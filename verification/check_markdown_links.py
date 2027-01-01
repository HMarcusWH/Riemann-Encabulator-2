"""Check authored Markdown navigation offline from the repository root.

Checks reachability from the README, repository paths, GitHub main and release
guide links, fragments and relative package links. Immutable upstream citations and other remote URLs remain
external. Fenced examples, display math, inline code and comments are excluded.

A release guide link names a commit, so what a reader receives is the tree at
that commit and not the worktree. Those links are resolved against the pinned
tree, read from the local object database, which is what catches a path or a
heading that the pin predates.
"""
import html
import json
import posixpath
import re
import subprocess
import sys
from types import SimpleNamespace
import unicodedata
from urllib.parse import unquote, urlsplit

from check_docs import ROOT, check_links, inventory
import document_index
from production_scope import REPOSITORY, package_policy


# Cross-package links must serve the same version as the staged crates.
# Pin the guide commit before packaging so archived pages retain their instructions.
GUIDE_REVISION = "993d324b3b6b04233c67c389d9a39c536d85af46"

LABEL = r"\[(?:\\.|[^\[\]\\]|\[(?:\\.|[^\[\]\\])*\])*\]"
# Bare destinations may contain escaped punctuation and balanced parentheses.
ATOM = r"(?:\\.|[^()\s\\])"
PARENS = rf"\((?:{ATOM}|\({ATOM}*\))*\)"
DEST = rf"(?:<(?P<angle>[^<>\n]*)>|(?P<bare>(?:{ATOM}|{PARENS})*))"
INLINE = re.compile(LABEL + r"\(\s*" + DEST + r"""(?:\s+(?:"[^"]*"|'[^']*'|\([^()]*\)))?\s*\)""")
DEFINITION = re.compile(r"^ {0,3}(?P<label>" + LABEL + r"):[ \t]*(?:\n[ \t]*)?" + DEST, re.M)
REFERENCE = re.compile(r"(?P<label>" + LABEL + r")\[(?P<ref>[^\[\]\n]*)\]")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
MATH_DELIMITER = re.compile(r"^ {0,3}\$\$[ \t]*$", re.M)
CODE = re.compile(r"(?<!`)(`+)(?!`)((?:[^\n]|\n(?![ \t]*\n))*?)(?<!`)\1(?!`)")
HTML_LINK = re.compile(r"""<(?:a\s+[^>]*?\bhref|img\s+[^>]*?\bsrc)\s*=\s*(["'])(.*?)\1""", re.I)
HTML_ANCHOR = re.compile(r"""<[a-z][^>]*?\b(?:id|name)\s*=\s*(["'])(.*?)\1""", re.I)


def mask(text):
    return re.sub(r"[^\n]", " ", text)


def mask_display_math(text):
    """Keep offsets while hiding coefficient expressions such as [z^n](f)."""
    markers = list(MATH_DELIMITER.finditer(text))
    # An unpaired delimiter makes the boundaries ambiguous. Check all links.
    if not markers or len(markers) % 2:
        return text
    result = []
    start = 0
    for left, right in zip(markers[::2], markers[1::2]):
        result.append(text[start:left.start()])
        result.append(mask(text[left.start():right.end()]))
        start = right.end()
    result.append(text[start:])
    return "".join(result)


def prose(source, errors):
    lines = []
    fence = None
    for number, line in enumerate(source.splitlines(), 1):
        match = FENCE.match(line)
        if fence is not None:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) and not match[2].strip():
                fence = None
            lines.append("")
        elif match and not (match[1][0] == "`" and "`" in match[2]):
            fence = match[1]
            start = number
            lines.append("")
        else:
            lines.append(line)
    if fence:
        errors.append(f"line {start}: unclosed code fence")
    body = re.sub(r"<!--.*?-->", lambda m: mask(m[0]), "\n".join(lines), flags=re.S)
    return mask_display_math(body)


def heading_slug(heading):
    code = []

    def store_code(match):
        code.append(match[2])
        return f"\x00{len(code) - 1}\x00"

    heading = CODE.sub(store_code, heading)
    heading = INLINE.sub(lambda m: m[0][1:m[0].index("](")], heading)
    heading = re.sub(r"<[^>]+>", "", heading)
    heading = re.sub(r"(?<!\w)(_+)(.+?)\1(?!\w)", r"\2", heading)
    heading = html.unescape(heading)
    heading = re.sub("\x00([0-9]+)\x00", lambda m: code[int(m[1])], heading).lower().strip()
    return "".join(c for c in heading if c in " -_" or unicodedata.category(c)[0] in "LNM").replace(" ", "-")


def anchors(body):
    visible = CODE.sub(lambda m: mask(m[0]), body)
    result = {html.unescape(m[2]) for m in HTML_ANCHOR.finditer(visible)}
    slugs = set()
    previous = ""
    for line in body.splitlines():
        match = re.match(r"^ {0,3}#{1,6}[ \t]+(.+?)\s*$", line)
        if match:
            heading = re.sub(r"\s+#+$", "", match[1])
        elif previous.strip() and re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*", line):
            heading = previous.strip()
        else:
            previous = line
            continue
        previous = ""
        base = heading_slug(heading)
        slug = base
        suffix = 0
        while slug in slugs:
            suffix += 1
            slug = f"{base}-{suffix}"
        slugs.add(slug)
    return result | slugs


def normalize_label(label):
    return " ".join(label.split()).casefold()


def destinations(body, errors):
    # Keep offsets stable so diagnostics identify the authored line.
    visible = CODE.sub(lambda m: mask(m[0]), body)
    definitions = {}
    links = []
    for m in DEFINITION.finditer(visible):
        label = normalize_label(m["label"][1:-1])
        value = m["angle"] if m["angle"] is not None else m["bare"]
        definitions.setdefault(label, value)
        links.append((m.start(), value))
    visible = DEFINITION.sub(lambda m: mask(m[0]), visible)
    for m in INLINE.finditer(visible):
        links.append((m.start(), m["angle"] if m["angle"] is not None else m["bare"]))
    visible = INLINE.sub(lambda m: mask(m[0]), visible)
    for m in REFERENCE.finditer(visible):
        label = normalize_label(m["ref"] or m["label"][1:-1])
        if label not in definitions:
            errors.append(f"line {visible.count(chr(10), 0, m.start()) + 1}: undefined reference [{label}]")
    links.extend((m.start(), m[2]) for m in HTML_LINK.finditer(visible))
    return [(body.count("\n", 0, offset) + 1, html.unescape(re.sub(r"\\([^\w\s])", r"\1", url)))
            for offset, url in links]


def core_package_paths(root, tracked):
    tree = SimpleNamespace(files=tracked, read=lambda name: (root / name).read_bytes())
    _, core = package_policy(tree)
    return core


def check_core_links(root, tracked):
    """Run the staged archive's link check on the core include list before building."""
    paths = core_package_paths(root, tracked)
    return check_links(root, paths, docs={p for p in paths if p.endswith(".md")})


def package_memberships(root, tracked):
    packages = [core_package_paths(root, tracked)]
    for name in sorted(tracked):
        if name.startswith(("profiles/", "companions/")) and name.endswith(("/Cargo.toml", "/pyproject.toml", "/package.json")):
            prefix = posixpath.dirname(name) + "/"
            files = {path for path in tracked if path.startswith(prefix)}
            if name.endswith("/package.json"):
                manifest = json.loads((root / name).read_bytes())
                allowed = {prefix + item.rstrip("/") for item in [*manifest["files"], "README.md", "package.json"]}
                files = {path for path in files if path in allowed or any(path.startswith(item + "/") for item in allowed)}
            packages.append(files)
    membership = {}
    for files in packages:
        package = (posixpath.commonpath(files), files)
        membership.update({path: package for path in files if path.endswith(".md")})
    return membership


class PinnedTree:
    """The tree at one commit, read from the local object database.

    A release guide link serves this tree and not the worktree, so a path the
    pin predates and a heading renamed since are both invisible to a check that
    resolves the link against the checked-out files.
    """

    def __init__(self, root, revision):
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError(f"Pinned navigation requires a full commit object ID: {revision}")
        self.revision = revision
        self._command = ["git", "--no-replace-objects", "-C", str(root)]
        if self._read("cat-file", "-t", revision) != b"commit\n":
            raise ValueError(f"Pinned navigation object is not a commit: {revision}")
        listing = self._read("ls-tree", "-r", "--name-only", "-z", revision)
        self.files = {name for name in listing.decode("utf-8").split("\0") if name}
        self._anchors = {}

    def _read(self, *arguments):
        try:
            return subprocess.check_output([*self._command, *arguments], stderr=subprocess.PIPE)
        except (OSError, subprocess.CalledProcessError) as error:
            raise ValueError(
                f"Pinned navigation unavailable at {self.revision}: fetch that commit "
                "before checking the release guide links"
            ) from error

    def read(self, path):
        return self._read("cat-file", "blob", f"{self.revision}:{path}")

    def anchors(self, path):
        """The anchors of a Markdown page in the pinned tree, or None if it holds none."""
        if path not in self._anchors:
            if path in self.files and path.lower().endswith((".md", ".markdown")):
                self._anchors[path] = anchors(prose(self.read(path).decode("utf-8"), []))
            else:
                self._anchors[path] = None
        return self._anchors[path]

    def lines(self, path):
        return len(self.read(path).splitlines())


def check(root, tracked, packages, pinned=None):
    """Audit the navigation. `pinned` is the `PinnedTree` release guide links serve.

    Without it those links fall back to the worktree, which cannot see a target
    the pin predates; the repository check always supplies one.
    """
    errors = []
    documents = sorted(p for p in tracked if p.lower().endswith((".md", ".markdown")))
    headings = {}
    links = {}
    navigation = {name: set() for name in documents}
    # These three pages promise a current, two-click route even for PDFs and text files.
    direct = {name: set() for name in ("README.md", "docs/README.md", document_index.INDEX)}
    counts = {"documents": len(documents), "local": 0, "current-main": 0, "release-guide": 0, "external": 0}
    for name in documents:
        issues = []
        body = prose((root / name).read_text(encoding="utf-8"), issues)
        headings[name] = anchors(body)
        links[name] = destinations(body, issues)
        errors.extend(f"{name}: {issue}" for issue in issues)

    for name, entries in links.items():
        for line, url in entries:
            parts = urlsplit(url)
            path = unquote(parts.path)
            fragment = unquote(parts.fragment)
            local = not parts.scheme and not parts.netloc
            if local:
                counts["local"] += 1
                if path.startswith("/"):
                    target = posixpath.normpath(path.lstrip("/"))
                else:
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
            snapshot = None
            if not local:
                live = re.fullmatch(rf"/{re.escape(REPOSITORY)}/(?:blob|tree)/(main|{GUIDE_REVISION})(?:/(.*))?", path)
                if parts.hostname != "github.com" or not live:
                    counts["external"] += 1
                    continue
                counts["current-main" if live[1] == "main" else "release-guide"] += 1
                target = posixpath.normpath(live[2] or ".")
                # The reader receives the pinned tree, so resolve against it.
                snapshot = pinned if live[1] != "main" else None
            package_root, available = packages.get(name, ("", tracked)) if local else ("", tracked)
            if snapshot is not None:
                available = snapshot.files
            at_pin = " at the pinned revision" if snapshot is not None else ""
            directory = target == "." or any(p.startswith(target + "/") for p in available)
            reason = None
            if package_root and target != package_root and not target.startswith(package_root + "/"):
                reason = "outside package"
            elif target not in available and not directory:
                reason = "outside package" if snapshot is None and target in tracked else f"missing target{at_pin}"
            elif target in available and snapshot is None and not (root / target).is_file():
                reason = "missing target"
            elif fragment:
                if directory:
                    target = posixpath.normpath(posixpath.join(target, "README.md"))
                page_anchors = snapshot.anchors(target) if snapshot is not None else headings.get(target)
                if page_anchors is not None:
                    if fragment not in page_anchors:
                        reason = f"missing heading or explicit anchor{at_pin}"
                else:
                    lines = re.fullmatch(r"L([1-9]\d*)(?:-L([1-9]\d*))?", fragment)
                    if not lines or target not in (snapshot.files if snapshot is not None else tracked):
                        reason = "unsupported fragment"
                    else:
                        first = int(lines[1])
                        last = int(lines[2] or lines[1])
                        length = snapshot.lines(target) if snapshot is not None else len((root / target).read_bytes().splitlines())
                        if not first <= last <= length:
                            reason = f"source line outside file{at_pin}"
            if reason:
                errors.append(f"{name}:{line}: {reason}: {url}")
            else:
                page = posixpath.join(target, "README.md") if directory and not fragment else target
                page = posixpath.normpath(page)
                if name in direct and snapshot is None and target == page and not directory:
                    direct[name].add(page)
                if page in navigation:
                    navigation[name].add(page)

    if document_index.INDEX in tracked:
        errors.extend(document_index.check(root, tracked, direct))

    # A cycle of valid links can still be invisible to a reader starting at the root.
    if "README.md" in navigation:
        seen = set()
        pending = ["README.md"]
        while pending:
            page = pending.pop()
            if page not in seen:
                seen.add(page)
                pending.extend(navigation[page] - seen)
        errors.extend(f"{page}: no navigation path from README.md" for page in sorted(navigation.keys() - seen))
    return counts, errors


if __name__ == "__main__":
    files = inventory(ROOT)
    if document_index.INDEX not in files:
        raise SystemExit("Missing tracked document index: " + document_index.INDEX)
    counts, errors = check(ROOT, files, package_memberships(ROOT, files), PinnedTree(ROOT, GUIDE_REVISION))
    print(f"Markdown navigation: {counts['documents']} documents, {counts['local']} local targets, "
          f"{counts['current-main']} current-main targets, {counts['release-guide']} release guide targets, "
          f"{counts['external']} external targets.")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        raise SystemExit(1)
