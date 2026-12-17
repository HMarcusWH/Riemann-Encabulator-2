"""Check historical profile source identities independently of the worktree."""

import hashlib
import re
import subprocess


def check_profile_snapshot(root, snapshot, paths):
    commit = snapshot["commit"]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Profile snapshot requires a full commit object ID")
    entries = snapshot["sources"]
    declared = {entry["path"]: entry for entry in entries}
    if len(declared) != len(entries) or set(declared) != set(paths):
        raise ValueError("Profile snapshot source list differs from the implementation")

    command = ["git", "--no-replace-objects", "-C", str(root), "cat-file"]

    def read_object(*arguments):
        try:
            return subprocess.check_output([*command, *arguments], stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as error:
            raise ValueError(f"Pinned profile source unavailable: {arguments[-1]}") from error

    if read_object("-t", commit) != b"commit\n":
        raise ValueError(f"Profile snapshot object is not a commit: {commit}")
    for path in paths:
        source = read_object("blob", f"{commit}:{path}")
        framed = f"blob {len(source)}\0".encode("ascii") + source
        identity = {
            "path": path,
            "sha256": hashlib.sha256(source).hexdigest(),
            "blob_sha1": hashlib.sha1(framed, usedforsecurity=False).hexdigest(),
        }
        if declared[path] != identity:
            raise ValueError(f"Profile source identity differs from the proposed snapshot: {path}")


PROFILE_SOURCES = "verification/profile_sources.json"
# docs/BUILD_PLAN.md fixes the three source kinds and defines source identity
# as the tuple below rather than as the ID or the display title.
SOURCE_KINDS = frozenset(("lean_declaration", "paper", "research_record"))
IDENTITY_FIELDS = (
    "kind",
    "repo",
    "commit",
    "path",
    "blob_sha1",
    "declaration",
    "locator",
)
SOURCE_FIELDS = frozenset(
    ("blob_sha1", "commit", "declaration", "id", "kind", "locator", "path", "repo"))


def profile_sources(root):
    """Return the profile source registry, keyed by ID.

    Profile contracts cite mathematical sources that the bounded core does not
    own. They cannot live in ``verification/theorem_map.json``: the production
    scope admits a source row there only when a selected core contract binds
    it, and ``docs/BUILD_PLAN.md`` states that an unbound row gives no
    coverage. This registry is the profile-side equivalent.
    """
    import json

    document = json.loads((root / PROFILE_SOURCES).read_bytes())
    if set(document) != {"schema_version", "sources"} or document["schema_version"] != 1:
        raise ValueError("Unexpected profile source registry shape")
    rows = {}
    identities = {}
    for row in document["sources"]:
        if set(row) != SOURCE_FIELDS:
            raise ValueError(f"Profile source row has unexpected fields: {row.get('id')}")
        # Typed before anything reads a value. BUILD_PLAN fixes every field of
        # this row as a string and says the schema is closed, with null allowed
        # only where it names one, so coercing with str() both accepts what the
        # schema forbids and crashes on what it cannot hash: a JSON null
        # declaration stringified to "None" and passed the emptiness test below,
        # a number or a boolean passed it too, and a list or an object reached
        # the identity tuple as an unhashable value and raised TypeError rather
        # than refusing the row.
        for field in ("id", "kind", "repo", "path", "locator"):
            if not isinstance(row[field], str) or not row[field].strip():
                raise ValueError(
                    f"Profile source field {field} must be a nonempty string: {row.get('id')}"
                )
        if not re.fullmatch(r"src:[A-Z][A-Z0-9]*(?:[-_][A-Z0-9]+)*", row["id"]):
            raise ValueError(f"Malformed profile source ID: {row['id']}")
        if row["id"] in rows:
            raise ValueError(f"Duplicate profile source ID: {row['id']}")
        for field in ("commit", "blob_sha1"):
            if not isinstance(row[field], str) or not re.fullmatch(r"[0-9a-f]{40}", row[field]):
                raise ValueError(f"Malformed {field} on profile source: {row['id']}")
        # Checked against the set rather than by elimination: a misspelled kind
        # with a null declaration used to fall through both branches below and
        # be accepted. docs/BUILD_PLAN.md fixes the three.
        if row["kind"] not in SOURCE_KINDS:
            raise ValueError(f"Unsupported profile source kind: {row['id']}")
        if row["kind"] == "lean_declaration":
            if not isinstance(row["declaration"], str) or not row["declaration"].strip():
                raise ValueError(f"Formal profile source without a declaration: {row['id']}")
        elif row["declaration"] is not None:
            raise ValueError(f"Context profile source asserts a declaration: {row['id']}")
        # BUILD_PLAN defines source identity as the tuple, not the ID, and
        # requires duplicate identities to be rejected even under distinct IDs.
        identity = tuple(row[field] for field in IDENTITY_FIELDS)
        if identity in identities:
            raise ValueError(
                f"Repeated profile source identity: {row['id']} and {identities[identity]}"
            )
        identities[identity] = row["id"]
        rows[row["id"]] = row
    return rows


def check_profile_anchors(root, contracts):
    """Require every contract anchor to name a row of the profile registry."""
    rows = profile_sources(root)
    for contract in contracts:
        # The s12 and s13 records predate the registry and cite no source.
        anchors = contract.get("anchors", [])
        if len(set(anchors)) != len(anchors):
            raise ValueError(f"Repeated source anchor in {contract['id']}")
        for anchor in anchors:
            if anchor not in rows:
                raise ValueError(f"Unregistered source anchor in {contract['id']}: {anchor}")
    return rows
