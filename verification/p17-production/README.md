# Exact replay of the public P17 crate

```sh
python3 -B verification/p17-production/replay.py
python3 -B -O verification/p17-production/replay.py
```

The probes link to the current crate through its public Gram-witness and
codimension-one-completion APIs. The original P17a and P17b fixture oracles
provide the independently authored requests and complete expected responses.
The replay binds their response digests and case counts and runs both Rust
profiles. Results are compared byte for byte. The original prototype
receipts and legacy API evidence keep their own exact commit identities.

The individual oracles and their original mathematical controls are in
[Gram witnesses](../source_audits/p17a/README.md) and [completion](../p17b/README.md).
