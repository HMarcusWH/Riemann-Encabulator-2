"""Build the reader's index from tracked paths, with no network or optional dependencies."""
import argparse
from collections import defaultdict
from html import escape
from pathlib import PurePosixPath
import posixpath
import re
from urllib.parse import quote

from check_docs import ROOT, inventory

INDEX = "docs/DOCUMENT_INDEX.md"
MARKDOWN = {".md", ".markdown", ".mdx"}
PUBLICATIONS = {".pdf", ".html", ".htm", ".ipynb", ".docx", ".odt", ".pptx"}
TEXT = {".txt", ".log"}
PROSE = {".rst", ".adoc", ".asciidoc", ".org", ".tex", ".typ", ".rtf"}
LEGAL = {"LICENSE", "NOTICE", "COPYING", "CITATION", "AUTHORS"}
SECTIONS = (
    "Project and contribution", "Guides and reference", "Worked Rust examples",
    "Solver and mathematical methods", "Releases and qualification", "Design decisions",
    "Rust profiles", "MCP and SDKs", "Discovery and other companions", "Proof runtime",
    "Research kits and comparisons", "Discovery studies", "Theorem studies", "Accumulation studies",
    "Integration and verification", "Measurement reports", "PDFs and offline tools",
    "Citation and licensing", "Plain text and logs",
)


def subject(name):
    """Classify by format first, then by the directory or topic within docs."""
    path = PurePosixPath(name)
    suffix = path.suffix.lower()
    if name == INDEX:
        return None
    if path.name.upper().split(".")[0] in LEGAL or suffix == ".cff":
        return "Citation and licensing"
    if suffix in PUBLICATIONS:
        return "PDFs and offline tools"
    if suffix in TEXT:
        return "Plain text and logs"
    if suffix not in MARKDOWN | PROSE:
        return None
    if len(path.parts) == 1:
        return "Project and contribution"
    if name.startswith("docs/"):
        if name.startswith("docs/guide/"):
            return "Worked Rust examples"
        if name.startswith("docs/adr/"):
            return "Design decisions"
        if path.name.startswith(("ALPHA", "RELEASE", "HISTORY")) or "QUALIFICATION" in path.name:
            return "Releases and qualification"
        if path.name.startswith(("BOARDMAN", "CAUSAL", "COMPOSITION", "CONDITION", "INTEGRAL",
                                 "SOLVER", "ZETA", "RESEARCH", "RECURRENCE", "SPECTRAL")):
            return "Solver and mathematical methods"
        return "Guides and reference"
    if name.startswith("profiles/"):
        return "Rust profiles"
    if name.startswith(("companions/mcp/", "companions/python-sdk/", "companions/solver/")):
        return "MCP and SDKs"
    if name.startswith(("companions/proof-runtime/", "companions/proof-verifier/")):
        return "Proof runtime"
    if name.startswith("companions/"):
        return "Discovery and other companions"
    if name.startswith("research/"):
        return {"autonomous": "Discovery studies", "theorems": "Theorem studies",
                "accumulation": "Accumulation studies"}.get(path.parts[1], "Research kits and comparisons")
    if name.startswith("verification/measurements/"):
        return "Measurement reports"
    if name.startswith(("qa/", "verification/")):
        return "Integration and verification"
    return "Project and contribution"


def entry(root, name):
    """Show the title and path together so similarly named reports stay distinct."""
    path = PurePosixPath(name)
    url = quote(posixpath.relpath(name, "docs"), safe="/-._~")
    title = ""
    if path.suffix.lower() in MARKDOWN:
        content = (root / name).read_text(encoding="utf-8-sig")
        heading = re.match(r"\s*#{1,2}\s+([^\n]+)", content)
        if heading:
            title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading[1]).strip()
    if path.suffix.lower() in PUBLICATIONS:
        title = path.stem.replace("-", " ").replace("_", " ") + " (" + path.suffix[1:].upper() + ")"
    label = escape(title or name, quote=False)
    label = re.sub(r"([\\\[\]_*~`])", r"\\\1", label)
    return f"- [{label}]({url})" + (f" · `{name}`" if title else "")


def render(root, tracked):
    groups = defaultdict(list)
    for name in sorted(tracked, key=lambda x: (x.casefold(), x)):
        group = subject(name)
        if group:
            groups[group].append(entry(root, name))
    assert set(groups) <= set(SECTIONS)
    total = sum(map(len, groups.values()))
    lines = [
        "# Complete document index", "",
        "[Project README](../README.md) · [Guides by task](README.md)", "",
        f"This index links to {total} other documents and text records in this checkout. "
        "Search by title or file path with Ctrl+F or ⌘F. Download HTML files to use them offline. "
        "Older reports describe the versions they tested.", "",
        "## Browse by topic", "",
    ]
    for section in SECTIONS:
        if section in groups:
            anchor = section.lower().replace(" ", "-")
            lines.append(f"- [{section}](#{anchor}) ({len(groups[section])})")
    for section in SECTIONS:
        if section in groups:
            lines.extend(["", "## " + section, "", *groups[section], "", "[Back to topics](#browse-by-topic)"])
    lines.extend(["", "<!-- Generated by verification/document_index.py. Stage new paths before rebuilding. -->", ""])
    return "\n".join(lines)


def check(root, tracked, direct):
    errors = []
    for name in ("README.md", "docs/README.md"):
        if INDEX not in direct[name]:
            errors.append(f"{name}: missing direct link to {INDEX}")
    missing = {p for p in tracked if subject(p)} - direct[INDEX]
    errors.extend(f"{INDEX}: missing direct link to {p}" for p in sorted(missing))
    if (root / INDEX).read_bytes() != render(root, tracked).encode():
        errors.append(f"{INDEX}: stale index. Stage new paths and run python3 -B verification/document_index.py --write")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate from the Git inventory")
    args = parser.parse_args()
    text = render(ROOT, inventory())
    target = ROOT / INDEX
    if args.write:
        target.write_text(text, encoding="utf-8", newline="\n")
    elif not target.is_file() or target.read_bytes() != text.encode():
        raise SystemExit("Stale document index. Stage new paths and run python3 -B verification/document_index.py --write")
    print(text.splitlines()[4].split(". ")[0])


if __name__ == "__main__":
    main()
