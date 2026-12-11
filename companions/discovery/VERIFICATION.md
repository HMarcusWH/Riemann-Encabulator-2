# Exact discovery verification

The standard-library Python verifier takes the original problem and a proposed certificate as separate inputs. It does not import the discovery engine or accept the engine’s statements about its own search. It verifies the mathematical conclusion against the caller’s problem. It does not determine the provenance of the problem or certify a timing claim.

## Run a complete example

From the companion directory with Python 3.10 or later, choose new paths for the evidence files.

~~~sh
python -B discover.py examples/common-quotient.json --write-evidence quotient-evidence.json
python -B verify.py examples/common-quotient.json quotient-evidence.json
python -B discover.py examples/observable-word.json --write-evidence word-evidence.json
python -B verify.py examples/observable-word.json word-evidence.json
~~~

The first input supplies two matrices and one output row in four-dimensional ambient coordinates. One application of the first operator gives a second independent row. Both operators preserve their span. The discovered result gives two-dimensional actions for the entire operator family. The second input asks for an ordered twelve-operator word applied to the same output. Its three observations have rank two. The verifier certifies the scalar **5952** for every consistent four-dimensional state.

Each invocation of `verify.py` emits JSON. Exit 0 means the supplied certificate passed, and the result includes its kind, the original problem digest and the verifier’s internal elapsed time in nanoseconds. Exit 2 distinguishes a malformed input or failed identity from a capacity refusal. Neither failure proves the original goal unachievable.

The observation route can also explicitly reuse the quotient, since both inputs have the same operators and initial output row.

~~~sh
python -B discover.py examples/observable-word.json --reuse quotient-evidence.json --write-evidence reused-word-evidence.json
python -B verify.py examples/observable-word.json reused-word-evidence.json
~~~

The reuse step reconstructs the exact quotient subgoal from the current input and replays the supplied envelope before reading its reduced actions. A mismatched or altered envelope is rejected. The following route then proceeds according to the requested mode with whatever search budget remains.

## Exact input and evidence

An observable input contains `kind: "observable"`, `dimension`, `rows`, `rhs`, `target`, `operators` and `word`. The equations are \(Ax=b\), with matrix `rows` and column `rhs`. Starting from `target`, multiply the row on the right by each numbered operator in `word` order. Thus `[i, j]` requests \(hA_iA_jx\). The empty word requests \(hx\).

A quotient input contains `kind: "quotient"`, `dimension`, `operators` and `outputs`. The operator matrices are square of the stated dimension. The outputs are rows acting on the original state. The goal is the smallest simultaneous invariant row space containing them and the associated linear model. An empty operator list or empty set of outputs is allowed. A zero-dimensional quotient uses an empty basis, one empty matrix per original operator and one empty output-coordinate row per original output.

All rational entries are strings of reduced integers or fractions such as `"4"` and `"-3/7"`, with a positive denominator and no trailing `/1`. Dimensions and zero-based indices are JSON integers. Extra fields, duplicate object keys and circular origin references are rejected. Reuse of the same valid parent in different origin records is allowed.

The envelope contains exactly `problem_sha256` and `certificate`. The digest is SHA-256 of the UTF-8 bytes from sorted-key compact JSON with ASCII escaping, equivalent to Python `json.dumps(problem, sort_keys=True, separators=(",", ":"), ensure_ascii=True)`. Whitespace and field order in the file are immaterial. The digest binds the complete input, including the operator word and nominal dimension. The mathematical checks still run with a matching digest.

## What replay proves

For an observable input, let \(g\) be the effective target row reconstructed in original coordinates. Each accepted kind has a distinct claim.

| Kind | Exact certificate fields besides `kind` | Replayed identities and conclusion |
|---|---|---|
| `forced` | `point`, `lambda`, `value` | \(Ax_0=b\), \(\lambda^{\mathsf T}A=g\) and \(\lambda^{\mathsf T}b=v\). The system is feasible and all its solutions give \(gx=v\). |
| `ambiguous` | `point`, `direction` | \(Ax_0=b\), \(Ad=0\) and \(gd\ne0\). The two consistent states \(x_0\) and \(x_0+d\) give different target values. |
| `inconsistent` | `left` | \(y^{\mathsf T}A=0\) and \(y^{\mathsf T}b\ne0\). Applying \(y\) to \(Ax=b\) would give a contradiction. |

These are complete status categories for exact rational observations without arithmetic limits. If the equations are consistent, the target row either lies in the row space or has nonzero pairing with a vector in the kernel. A bounded search can still leave the verdict open.

For a quotient, `basis` is a row matrix \(D\) with independent rows, `actions` are the reduced matrices \(R_i\), and `output_map` is \(C\). Replay checks \(D A_i=R_iD\) for each \(i\) and \(O=CD\) for the original output matrix \(O\). It also independently checks full row rank by forward elimination. Repeated substitution proves \(O A_{i_1}\cdots A_{i_k}x=C R_{i_1}\cdots R_{i_k}Dx\) for every state and every finite word.

The `origins` list provides the other inclusion needed for minimality. An origin `["output", j]` reproduces the \(j\)-th original output. An origin `["step", k, i]` reproduces a previous basis row times the specified original operator. Replay checks each equality, including the strict earlier-row condition. Induction shows that every basis row belongs to every common invariant row space containing \(O\). Conversely, the intertwining and output identities give such an invariant space directly. These two inclusions prove minimality in the linear model with the stated operators and outputs. A closed span alone would prove only preservation, and could include gratuitous dimensions.

## Verification bounds and qualifications

The verifier admits at most 24 original state coordinates, 24 observation or output rows, six operators and 128 indices per word. Problem and evidence files are capped at 256 KiB and 1 MiB respectively. The per-component decimal cap is 256 digits on original rational input and 4,096 on evidence. Rational arithmetic checks a 16,384-bit cap on reduced numerical intermediates, including additive partial sums. Host arithmetic can allocate temporary unreduced integers inside a single operation. These bounds restrict the executable procedure. They do not narrow the mathematical claim of an accepted certificate.

The ambient word check can cost more than the reduced search. This independent replay provides a reference and can refuse a very large but mathematically valid certificate if its own route exceeds a cap. A future low-cost verifier would need to replay the intermediate quotient proof, bind its operators and initial row to the original target, and check the final lift. The prototype exposes a quotient envelope for replay but the terminal checker still recomputes the original word. Report that verification cost separately.

Run the unit and integration checks from this directory.

~~~sh
python -B -m unittest discover -s . -p 'test_*.py'
~~~

The verifier checks both proper and full-dimensional quotients, open budget stops, numeric limits, exact word order, empty systems and intentionally altered certificates. The integration checks compute independently enumerated row ranks from Gram principal minors on fresh small seeded inputs. Those are regression checks. They do not establish benchmark superiority or a held-out research discovery advantage.
