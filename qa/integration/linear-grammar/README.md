# Shared linear certificate grammar

Issue #52, U4. One grammar for the `rank`, `kernel` and `solve` bodies of `encabulator/linear-certificate-v1`. [`verification/check_linear.py`](../../../verification/check_linear.py) and `encabulator-linear check` must give each case in `cases.json` the same verdict.

| Part | Rule |
| --- | --- |
| Matrix shape | `entries` must be a JSON array. Use `[]` for the zero matrix. The empty object and empty string are invalid. |
| Nullability | A rank certificate's `kernel` is absent or null when there is none. A solve body has exactly the keys `solution` and `witness`, one of them null. |
| Indices | Sparse entries have strictly increasing natural indices in range. Minor rows, minor columns and free columns are distinct. |
| Residues | A modular residue is a canonical decimal string for a value in (0, p): no JSON integer, float, sign, space or leading zero. |
| Rationals | A value is an integer or a reduced rational string, never zero in a sparse entry. |
| Counts | A kernel has n − rank vectors and n − rank free columns. A rank below min(rows, columns) needs the kernel basis. |

## Cases

The suite has 42 cases. Both readers accept 10 and refuse 32.

- **Positive examples** include a modular kernel over F₇, a solution, an inconsistency witness and four rank certificates. A single rank-zero certificate tests all three empty containers against the same matrix digest.
- **Accepted variants.** A full-rank certificate with `kernel` null or absent, a rank equal to the row count without a kernel, and an integer value in a sparse rational entry.
- **Refused variants.** Eleven malformed residues, repeated, unsorted, string and out-of-range residue indices, wrong counts, string primes and ranks, every malformed solve body, and noncanonical sparse rationals.

## Before this grammar

On 2026-12-26 the two checkers disagreed on 5 of the original 39 cases, and both accepted 4 malformed ones.

| Case | Rust before | Python before |
| --- | --- | --- |
| Residue as a JSON integer, a float, or with a space | refused | accepted |
| Solve body without its `witness` or `solution` key | refused | accepted |
| Residue `+2` or `02` | accepted | accepted |
| Repeated or unsorted residue indices | accepted | accepted |
| Solve body with an extra key | accepted | accepted |

Both now follow the table above. The one stored file this affected is noted in the [cubical fixtures](../beilinson-soule/cubical/README.md#changes-to-stored-files).

## Reproduce

```sh
python3 -IB qa/integration/linear-grammar/make.py --out /tmp/lg
diff -r -x make.py -x README.md /tmp/lg qa/integration/linear-grammar
python3 -IB -m unittest discover -s verification -p test_linear_grammar.py -v
ENCABULATOR_LINEAR=companions/mcp/native/target/release/encabulator-linear \
  python3 -IB -m unittest discover -s verification -p test_linear_grammar.py -v
```

`make.py` derives the variants from `positive/` with the standard library alone. The MCP test `test_shared_certificate_grammar` runs the same cases through the native `linear_check` route.
