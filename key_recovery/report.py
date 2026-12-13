"""Render the blinded key-recovery study as deterministic Markdown.

The renderer is deliberately conservative.  It will not turn successful modern
known-answer tests into key-recovery evidence, and it will not print a positive
Encabulator assessment unless every predeclared decision criterion is present
and true.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import median
from typing import Any, Iterable, Mapping, Sequence


ASSESSMENTS = (
    "demonstrated finite advantage",
    "no demonstrated advantage",
    "inconclusive",
    "demonstrated disadvantage",
)

KAT_BOUNDARY = (
    "Passing these known-answer vectors demonstrates compatible computation only. "
    "It is not hidden-key recovery, cryptanalysis, or evidence that production "
    "cryptography was broken."
)

_CRITERIA = (
    ("correctness_not_worse", "Literal recovery is not worse than the best baseline"),
    ("certificates_valid", "Every accepted Encabulator result replays independently"),
    ("cost_interval_below_one", "The full 95% primary cost-ratio interval is below 1"),
    ("full_cost_included", "Preprocessing and certificate construction are included"),
    ("independent_rerun_same_direction", "An independent rerun has the same direction"),
    ("ablation_supports_mathematics", "Reduction ablation attributes the gain to the named mathematics"),
    ("leakage_excluded", "Leakage, caching, and implementation-only explanations are excluded"),
)

_ALIASES = {
    "correctness_not_worse": ("correctness_not_worse", "recovery_not_worse", "success_not_worse"),
    "certificates_valid": ("certificates_valid", "certificate_replay_complete", "all_certificates_valid"),
    "cost_interval_below_one": (
        "cost_interval_below_one",
        "primary_interval_below_one",
        "ci_below_one",
    ),
    "full_cost_included": ("full_cost_included", "preprocessing_included", "end_to_end_cost"),
    "independent_rerun_same_direction": (
        "independent_rerun_same_direction",
        "rerun_same_direction",
        "reproduced_direction",
    ),
    "ablation_supports_mathematics": (
        "ablation_supports_mathematics",
        "ablation_passed",
        "mathematical_ablation",
    ),
    "leakage_excluded": ("leakage_excluded", "no_leakage", "leakage_controls_passed"),
}


def _read_json(path: str | Path) -> Any:
    with Path(path).open("r", encoding="utf-8") as stream:
        return json.load(stream)


def _coerce(value: str) -> Any:
    value = value.strip()
    if not value:
        return None
    lower = value.lower()
    if lower in {"true", "false"}:
        return lower == "true"
    try:
        return int(value)
    except ValueError:
        try:
            return float(value)
        except ValueError:
            return value


def read_rows(path: str | Path) -> list[dict[str, Any]]:
    """Read raw result rows from CSV or a JSON results envelope."""

    source = Path(path)
    if source.suffix.lower() == ".csv":
        with source.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not reader.fieldnames:
                raise ValueError("raw results CSV has no header")
            return [
                {key: _coerce(value or "") for key, value in row.items() if key is not None}
                for row in reader
            ]
    if source.suffix.lower() in {".jsonl", ".ndjson"}:
        rows = []
        with source.open("r", encoding="utf-8") as stream:
            for number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                value = json.loads(line)
                if not isinstance(value, Mapping):
                    raise ValueError(f"raw result line {number} is not an object")
                rows.append(dict(value))
        return rows
    value = _read_json(source)
    if isinstance(value, list):
        rows = value
    elif isinstance(value, Mapping):
        rows = next(
            (value[key] for key in ("rows", "results", "measurements") if isinstance(value.get(key), list)),
            None,
        )
        if rows is None:
            raise ValueError("raw results JSON has no rows/results/measurements array")
    else:
        raise ValueError("raw results must be a JSON object or array")
    if not all(isinstance(row, Mapping) for row in rows):
        raise ValueError("every raw result row must be an object")
    return [dict(row) for row in rows]


def _kat_rows(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        rows = value
    elif isinstance(value, Mapping):
        rows = next(
            (
                value[key]
                for key in ("tests", "vectors", "results", "known_answer_tests")
                if isinstance(value.get(key), list)
            ),
            None,
        )
        if rows is None:
            rows = [
                {"primitive": name, **dict(result)}
                for name, result in value.items()
                if isinstance(result, Mapping)
            ]
    else:
        raise ValueError("KAT artifact must be an object or array")
    if not all(isinstance(row, Mapping) for row in rows):
        raise ValueError("every KAT result must be an object")
    return [dict(row) for row in rows]


def _pick(mapping: Mapping[str, Any], names: Sequence[str], default: Any = None) -> Any:
    for name in names:
        if name in mapping and mapping[name] not in (None, ""):
            return mapping[name]
    # Benchmark envelopes retain typed subobjects in JSONL while CSV uses a
    # flattened projection.  Search only known row containers before a suffix
    # lookup, keeping identifiers at the row root authoritative.
    for container in ("metrics", "timings", "resources", "correctness", "certificate", "case"):
        nested = mapping.get(container)
        if not isinstance(nested, Mapping):
            continue
        for name in names:
            if name in nested and nested[name] not in (None, ""):
                return nested[name]
    flat = _flatten(mapping)
    for name in names:
        for path, value in flat.items():
            if path.endswith("." + name.lower()) and value not in (None, ""):
                return value
    return default


def _flatten(mapping: Mapping[str, Any], prefix: str = "") -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in mapping.items():
        name = f"{prefix}.{key}" if prefix else str(key)
        result[name.lower()] = value
        if isinstance(value, Mapping):
            result.update(_flatten(value, name))
    return result


def _find(summary: Mapping[str, Any], names: Sequence[str], default: Any = "not recorded") -> Any:
    flat = _flatten(summary)
    for name in names:
        name = name.lower()
        if name in flat and flat[name] not in (None, ""):
            return flat[name]
        for path, value in flat.items():
            if path.endswith("." + name) and value not in (None, ""):
                return value
    return default


def _bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"true", "yes", "pass", "passed", "accepted", "verified", "recovered", "success"}:
            return True
        if text in {"false", "no", "fail", "failed", "rejected", "invalid"}:
            return False
    return None


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if result == result and result not in (float("inf"), float("-inf")) else None


def _md(value: Any) -> str:
    if value is None:
        return "not recorded"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (dict, list, tuple)):
        value = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return str(value).replace("|", "\\|").replace("\n", " ")


def _percent(numerator: int, denominator: int) -> str:
    return "not measured" if denominator == 0 else f"{100 * numerator / denominator:.1f}% ({numerator}/{denominator})"


def _format_ns(value: float | None) -> str:
    if value is None:
        return "not measured"
    if value < 1_000:
        return f"{value:.0f} ns"
    if value < 1_000_000:
        return f"{value / 1_000:.2f} us"
    if value < 1_000_000_000:
        return f"{value / 1_000_000:.3f} ms"
    return f"{value / 1_000_000_000:.3f} s"


def _format_bytes(value: float | None) -> str:
    if value is None:
        return "not measured"
    units = ("B", "KiB", "MiB", "GiB")
    index = 0
    while value >= 1024 and index < len(units) - 1:
        value /= 1024
        index += 1
    return f"{value:.1f} {units[index]}" if index else f"{value:.0f} {units[index]}"


def _row_family(row: Mapping[str, Any]) -> str:
    return str(_pick(row, ("family", "cipher", "cipher_family", "system"), "unspecified"))


def _row_difficulty(row: Mapping[str, Any]) -> str:
    return str(_pick(row, ("difficulty", "level", "difficulty_level"), "unspecified"))


def _row_solver(row: Mapping[str, Any]) -> str:
    return str(_pick(row, ("solver", "method", "route", "solver_class"), "unspecified"))


def _success(row: Mapping[str, Any], *, functional: bool = False) -> bool:
    names = (
        (
            "functional_recovery",
            "functional_success",
            "equivalent_recovery",
            "recovery_success",
            "equivalent_success",
        )
        if functional
        else (
            "literal_recovery",
            "exact_recovery",
            "exact_success",
            "key_recovered",
            "success",
            "recovered",
        )
    )
    return _bool(_pick(row, names, False)) is True


def _certificate(row: Mapping[str, Any]) -> bool | None:
    return _bool(
        _pick(
            row,
            (
                "certificate_verified",
                "certificate_correct",
                "certificate_valid",
                "certificate_replay",
                "certificate_status",
            ),
        )
    )


def _metric(row: Mapping[str, Any], names: Sequence[str]) -> float | None:
    # Preserve semantic alias priority across flattened and nested schemas.
    for name in names:
        value = _number(_pick(row, (name,)))
        if value is not None:
            return value
    return None


def _groups(rows: Iterable[Mapping[str, Any]]) -> list[tuple[tuple[str, str, str], list[Mapping[str, Any]]]]:
    grouped: dict[tuple[str, str, str], list[Mapping[str, Any]]] = {}
    for row in rows:
        grouped.setdefault((_row_family(row), _row_difficulty(row), _row_solver(row)), []).append(row)
    return sorted(grouped.items())


def _correctness_table(rows: list[Mapping[str, Any]]) -> str:
    lines = [
        "| Family | Difficulty | Solver | Rows | Literal recovery | Functional recovery | Certificates |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for (family, difficulty, solver), group in _groups(rows):
        literal = sum(_success(row) for row in group)
        functional = sum(_success(row, functional=True) or _success(row) for row in group)
        certs = [_certificate(row) for row in group]
        measured = [value for value in certs if value is not None]
        cert_text = "not measured" if not measured else f"{sum(measured)}/{len(measured)}"
        lines.append(
            f"| {_md(family)} | {_md(difficulty)} | {_md(solver)} | {len(group)} | "
            f"{_percent(literal, len(group))} | {_percent(functional, len(group))} | {cert_text} |"
        )
    if len(lines) == 2:
        lines.append("| none | none | none | 0 | not measured | not measured | not measured |")
    return "\n".join(lines)


def _performance_table(rows: list[Mapping[str, Any]]) -> str:
    lines = [
        "| Family | Difficulty | Solver | Median total CPU | Median wall | Median operations | Peak memory |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for (family, difficulty, solver), group in _groups(rows):
        cpus = [
            value
            for row in group
            if (value := _metric(
                row, ("full_cpu_ns", "total_cpu_ns", "cpu_ns", "execution_cpu_ns")
            )) is not None
        ]
        walls = [
            value
            for row in group
            if (value := _metric(
                row,
                ("full_wall_ns", "total_wall_ns", "execution_time_ns", "wall_ns", "time_ns"),
            )) is not None
        ]
        operations = [
            value
            for row in group
            if (value := _metric(
                row,
                ("full_operations", "total_operations", "operations", "mathematical_operations"),
            ))
            is not None
        ]
        memories = [
            value
            for row in group
            if (value := _metric(
                row,
                (
                    "full_peak_tracemalloc_bytes",
                    "peak_rss_bytes",
                    "peak_memory_bytes",
                    "memory_peak_bytes",
                    "peak_tracemalloc_bytes",
                ),
            )) is not None
        ]
        lines.append(
            f"| {_md(family)} | {_md(difficulty)} | {_md(solver)} | "
            f"{_format_ns(median(cpus) if cpus else None)} | "
            f"{_format_ns(median(walls) if walls else None)} | "
            f"{_md(round(median(operations), 3) if operations else 'not measured')} | "
            f"{_format_bytes(max(memories) if memories else None)} |"
        )
    if len(lines) == 2:
        lines.append("| none | none | none | not measured | not measured | not measured | not measured |")
    return "\n".join(lines)


def _extract_criteria(summary: Mapping[str, Any]) -> dict[str, bool | None]:
    candidates: list[Mapping[str, Any]] = []
    for name in ("decision_rule", "decision", "assessment_evidence", "criteria"):
        value = summary.get(name)
        if isinstance(value, Mapping):
            candidates.append(value)
            nested = value.get("criteria")
            if isinstance(nested, Mapping):
                candidates.insert(0, nested)
    flat = _flatten(summary)
    criteria: dict[str, bool | None] = {}
    for canonical, _ in _CRITERIA:
        value: Any = None
        found = False
        for source in candidates:
            for alias in _ALIASES[canonical]:
                if alias in source:
                    value, found = source[alias], True
                    break
            if found:
                break
        if not found:
            for alias in _ALIASES[canonical]:
                for path, candidate in flat.items():
                    if path == alias or path.endswith("." + alias):
                        value, found = candidate, True
                        break
                if found:
                    break
        criteria[canonical] = _bool(value) if found else None
    return criteria


def assess(summary: Mapping[str, Any]) -> tuple[str, str, dict[str, bool | None]]:
    """Apply the predeclared rule, conservatively treating missing evidence."""

    criteria = _extract_criteria(summary)
    missing = [name for name, value in criteria.items() if value is None]
    false = [name for name, value in criteria.items() if value is False]
    flat = _flatten(summary)
    higher = any(
        _bool(value) is True
        for path, value in flat.items()
        if path.endswith(("cost_interval_above_one", "encabulator_cost_reliably_higher", "reliably_higher_cost"))
    )

    if not missing and not false:
        classification = ASSESSMENTS[0]
        reason = (
            "All seven predeclared criteria are present and true: correctness and replay are "
            "preserved, the complete primary interval favors the Encabulator, the result "
            "reproduces, and the ablation/leakage controls support a mathematical attribution."
        )
    elif criteria["correctness_not_worse"] is False or higher:
        classification = ASSESSMENTS[3]
        reason = (
            "The Encabulator is worse on recovery correctness or its complete primary cost is "
            "reliably higher. Under the predeclared rule this is a demonstrated disadvantage."
        )
    elif missing:
        classification = ASSESSMENTS[2]
        reason = (
            "The predeclared rule cannot be completed because evidence is missing for: "
            + ", ".join(missing)
            + ". A positive claim is therefore prohibited."
        )
    else:
        classification = ASSESSMENTS[1]
        reason = (
            "All decision fields are present, but at least one required criterion failed: "
            + ", ".join(false)
            + ". Correct computation or certificate replay alone does not demonstrate advantage."
        )
    return classification, reason, criteria


def _kat_table(kats: list[Mapping[str, Any]]) -> str:
    lines = [
        "| Primitive | Variant/vector | Provenance | Result | Interpretation |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in kats:
        primitive = _pick(row, ("primitive", "algorithm", "name"), "unspecified")
        variant = _pick(row, ("variant", "vector", "vector_id", "id", "case"), "unspecified")
        source = _pick(
            row,
            ("source", "source_url", "standard", "provenance", "url", "citation"),
            "not recorded",
        )
        passed = _bool(_pick(row, ("passed", "success", "match", "verified", "status")))
        result = "PASS" if passed is True else "FAIL" if passed is False else "not measured"
        lines.append(
            f"| {_md(primitive)} | {_md(variant)} | {_md(source)} | {result} | computation only |"
        )
    if len(lines) == 2:
        lines.append("| none | none | not recorded | not measured | computation only |")
    return "\n".join(lines)


def _list_section(value: Any, empty: str) -> str:
    if value in (None, "", [], {}):
        return f"- {empty}"
    if isinstance(value, Mapping):
        return "\n".join(f"- **{_md(key)}:** {_md(item)}" for key, item in sorted(value.items()))
    if isinstance(value, (list, tuple)):
        return "\n".join(f"- {_md(item)}" for item in value) or f"- {empty}"
    return f"- {_md(value)}"


def _summary_value(summary: Mapping[str, Any], name: str) -> Any:
    value = summary.get(name)
    if value is not None:
        return value
    for parent in ("decision", "assessment", "results", "study"):
        nested = summary.get(parent)
        if isinstance(nested, Mapping) and name in nested:
            return nested[name]
    return None


def build_report(
    summary: Mapping[str, Any],
    rows: Iterable[Mapping[str, Any]],
    kats: Any,
    *,
    input_hashes: Mapping[str, str] | None = None,
) -> str:
    """Return a complete report containing no unresolved result placeholders."""

    if not isinstance(summary, Mapping):
        raise TypeError("summary must be a mapping")
    raw = [dict(row) for row in rows]
    if not all(isinstance(row, Mapping) for row in raw):
        raise TypeError("raw rows must be mappings")
    kat_values = _kat_rows(kats)
    classification, reason, criteria = assess(summary)

    identity = (
        ("Run ID", _find(summary, ("run_id", "id"))),
        ("Encabulator revision", _find(summary, ("encabulator_revision", "revision", "commit"))),
        ("Encabulator tree", _find(summary, ("encabulator_tree", "tree_sha", "tree"))),
        ("Public challenge SHA-256", _find(summary, ("public_sha256", "public_challenge_sha256"))),
        ("Answer commitment", _find(summary, ("answer_commitment", "answers_sha256"))),
        ("Frozen solver-output SHA-256", _find(summary, ("output_sha256", "solver_output_sha256"))),
        ("Raw benchmark SHA-256", _find(summary, ("raw_sha256", "raw_results_sha256"))),
        ("Repetitions", _find(summary, ("repetitions", "repeat_count"))),
        ("Host/runtime", _find(summary, ("host_runtime", "runtime", "host"))),
    )
    identity_lines = ["| Field | Measured value |", "| --- | --- |"]
    identity_lines.extend(f"| {label} | `{_md(value)}` |" for label, value in identity)
    if input_hashes:
        identity_lines.extend(
            f"| Renderer input: {_md(name)} | `{_md(value)}` |" for name, value in sorted(input_hashes.items())
        )

    criteria_lines = ["| Predeclared criterion | Result |", "| --- | --- |"]
    labels = dict(_CRITERIA)
    for name, value in criteria.items():
        result = "PASS" if value is True else "FAIL" if value is False else "NOT RECORDED"
        criteria_lines.append(f"| {_md(labels[name])} | {result} |")

    accepted = sum(_success(row) for row in raw)
    functional = sum(_success(row, functional=True) or _success(row) for row in raw)
    cert_values = [_certificate(row) for row in raw]
    cert_measured = [value for value in cert_values if value is not None]
    kat_pass = sum(
        _bool(_pick(row, ("passed", "success", "match", "verified", "status"))) is True
        for row in kat_values
    )

    report = f"""# Riemann Encabulator blinded key-recovery research report

## Executive result

**Assessment under the predeclared rule: {classification}.**

{reason}

Across {len(raw)} raw solver measurements, literal recovery was {_percent(accepted, len(raw))} and functional/equivalent recovery was {_percent(functional, len(raw))}. Independently measured certificate checks passed {_percent(sum(cert_measured), len(cert_measured)) if cert_measured else 'not measured'}. The separate modern compatibility track passed {_percent(kat_pass, len(kat_values))}.

This assessment applies only to the pinned educational cases, solver configurations, budgets, and host recorded below. It does not imply that a production cipher or real key was broken.

## Research question and scope

The experiment asks whether the Encabulator's mathematical architecture provides a measurable advantage over exhaustive search and the best applicable conventional educational solver when recovering withheld keys. The null hypothesis is no advantage. Cases are confined to deliberately weakened Hill, Vigenere, substitution, S-DES, toy RSA, and toy SPN systems with bounded educational keyspaces.

Exact encryption, decryption, hashing, or certificate replay is not counted as hidden-key recovery. Literal planted-key recovery is primary; members of a precommitted functional equivalence class are reported separately.

## Blinding and methodology

An independent generator writes public challenges and a private answer envelope. The answer SHA-256 commitment is published before solvers receive an isolated directory containing only public inputs. Solver outputs are canonicalized and frozen by hash before reveal. The evaluator then checks the answer commitment, scores only frozen outputs, enumerates ambiguous/equivalent keys within the bounded domain, and replays certificates in a separate process.

Exhaustive, conventional, and Encabulator routes receive identical public observations and limits. End-to-end cost includes parsing, solver-specific preprocessing, residual search, candidate validation, certificate construction, serialization, and verification. Structured and random controls, changed-goal/certificate controls, leakage sentinels, fresh-process repetitions, and an independent rerun distinguish finite mathematical reductions from implementation effects and benchmark artifacts.

## Frozen run identity

{chr(10).join(identity_lines)}

Hash commitments detect modification but are not signatures or external attestations.

## Key-recovery correctness

{_correctness_table(raw)}

The denominator is the number of raw measurements in each displayed cell, including recorded opens and resource failures. Equivalent-key acceptance cannot silently become literal planted-key recovery.

## End-to-end performance

{_performance_table(raw)}

Operation totals are interpreted only within their versioned counter schema. Rational operations, modular products, S-box lookups, and candidate encryptions are not treated as interchangeable units. Timing comparisons are paired by challenge and include preprocessing and certificate costs.

## Certificates, controls, and reproducibility

{_list_section(_summary_value(summary, 'certificates'), 'No certificate summary was recorded.')}

{_list_section(_summary_value(summary, 'reproducibility'), 'No reproducibility summary was recorded.')}

{_list_section(_summary_value(summary, 'controls'), 'No control summary was recorded.')}

## Predeclared decision rule

Correctness gates performance. A finite advantage requires every criterion below. A successful KAT or certificate alone is insufficient.

{chr(10).join(criteria_lines)}

Ratios are Encabulator divided by baseline, so values below 1 favor the Encabulator. A positive conclusion requires the complete 95% primary paired-cost interval below 1, the same direction in the clean rerun, and an ablation that removes the gain when the named reduction is removed.

## Modern cryptographic compatibility (separate experiment)

**{KAT_BOUNDARY}**

{_kat_table(kat_values)}

These rows never contribute to recovery success rates or the architecture-advantage decision.

## Negative results

{_list_section(_summary_value(summary, 'negative_results'), 'No explicit negative-result narrative was recorded; consult the raw rows, including opens and failures.')}

## Limitations

{_list_section(_summary_value(summary, 'limitations'), 'The summary supplied no additional run-specific limitations.')}

Irrespective of outcome, the experiment is limited to small educational keyspaces, chosen observation models, finite samples and scaling ranges, one pinned Encabulator revision, solver-engineering differences, and host-dependent timings. Public deterministic seeds improve reproducibility but do not make these workloads representative of real cryptanalysis.

## Final assessment

**{classification}.** {reason}

The conclusion separates three capabilities: hidden-key recovery, independent certificate verification, and modern known-answer compatibility. Only the first, under the complete predeclared rule, can answer the research question.
"""
    if "PENDING" in report or "{{" in report or "}}" in report:
        raise ValueError("renderer produced an unresolved result placeholder")
    return report.rstrip() + "\n"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate_report(
    summary_path: str | Path,
    results_path: str | Path,
    kats_path: str | Path,
    output_path: str | Path,
) -> Path:
    """Load artifacts, render the report, and write UTF-8 Markdown."""

    summary_file, results_file, kats_file = map(Path, (summary_path, results_path, kats_path))
    summary = _read_json(summary_file)
    if not isinstance(summary, Mapping):
        raise ValueError("summary artifact must be a JSON object")
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    document = build_report(
        summary,
        read_rows(results_file),
        _read_json(kats_file),
        input_hashes={
            "summary": _sha256(summary_file),
            "raw results": _sha256(results_file),
            "KAT results": _sha256(kats_file),
        },
    )
    output.write_text(document, encoding="utf-8", newline="\n")
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--kats", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    print(generate_report(args.summary, args.results, args.kats, args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
